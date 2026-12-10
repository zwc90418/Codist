"""评审输入绑定、coverage、stale、三道门与文档收据输入边界（REQ-129/131/208）。"""

from __future__ import annotations

from bisect import bisect_right
import json
import re
from functools import cache
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import arch_schema, doc_delta, doc_facts, doc_materials, doc_snapshot, doc_review, drawing_archive, drawing_parse, drawing_registry, review_debt, review_inputs, review_model, review_rubric, review_schema, review_store, slice_digest
from .canonical import canonical_bytes, sha256_hex
from .doc_delta import ART_KEYS, INHERIT_SHAS, explicit_pin_problem, is_hex64, is_int, pins_status, prove_hops, scope_pairs, validated_inherited
from .doc_receipt_binding import CheckedJSON, HostBinding, MaterialEvidence, Rejected, SealedBytes, check_evidence_shards, check_upstream_lines, resolve_cross_drawing_pins, seal_prior_bytes
from .doc_snapshot import SnapshotSession, VerifiedSnapshot, open_operation
from .ledger_store import Ledger

PLAN_PATH = review_store.PLAN_LABEL
#: 本模块会返回的拒绝码（都在既有码表里登记）。
CODES = frozenset({"E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE", "E_REVIEW_RECORD_STALE", "E_TYPE_MISMATCH"})
#: 材料 label 的“可落盘复核”后缀：材料哈希必须绑到能重新读出的字节。
_PATH_SUFFIXES = (".md", ".json", ".txt", ".yaml", ".yml")

def _finding(code: str, path: str, message: str) -> dict[str, str]:
    """stale/缺项一律 ``severity=block``：没有 warning 出口。"""
    if code not in CODES:
        raise ValueError(f"review_checks 不许返回未登记的码：{code}")
    return review_schema.finding(code, path, message)

def _scope_view(scope: Any) -> tuple[dict[str, list[str]] | None, list[dict[str, str]]]:
    """把 ``scope`` 读成四个面；坏项拒，不能静默缩小覆盖范围。"""
    if not isinstance(scope, Mapping):
        return None, [_finding("E_FIELD_MISSING", "/scope", "缺 scope（锚点/REQ/AC/task）：coverage 无从逐项核对；不拿报告里的 coverage 自证覆盖")]
    view: dict[str, list[str]] = {}
    problems: list[dict[str, str]] = []
    for field in review_schema.COVERAGE_FIELDS:
        if field not in scope:
            view[field] = []
            continue
        items = scope[field]
        if items is None or not isinstance(items, list):
            problems.append(_finding("E_TYPE_MISMATCH", f"/scope/{field}", f"scope.{field} 必须是字符串数组（显式 null 不是空范围，没有也写 []）"))
            view[field] = []
            continue
        if bad := [item for item in items if not isinstance(item, str) or not item.strip()]:
            problems.append(_finding("E_TYPE_MISMATCH", f"/scope/{field}", f"scope.{field} 含非字符串/空项 {bad!r}：不可核范围不能静默丢弃"))
        view[field] = [item for item in items if isinstance(item, str) and item.strip()]
    return view, problems

def _coverage_view(value: Any) -> dict[str, list[str]]:
    coverage = value if isinstance(value, Mapping) else {}
    return {f: ([x for x in v if isinstance(x, str)] if isinstance(v := coverage.get(f), list) else []) for f in review_schema.COVERAGE_FIELDS}

def _stale(findings: list[dict[str, str]], path: str, message: str) -> None:
    findings.append(_finding("E_REVIEW_RECORD_STALE", path, message))

def _check_artifact(root: str | Path, artifact: Any, findings: list[dict[str, str]]) -> dict[str, Any] | None:
    """制品字节绑定：读已注册产物，核 sha256 与 bytes_len。"""
    if not isinstance(artifact, Mapping):
        findings.append(_finding("E_FIELD_MISSING", "/input/artifact", "input.artifact 必须是 {kind,id,rev,label,sha256,bytes_len,path}"))
        return None
    if missing := [key for key in ("kind", "id", "rev", "sha256", "bytes_len") if key not in artifact]:
        findings.append(_finding("E_FIELD_MISSING", "/input/artifact", f"input.artifact 缺 {missing}：没有字节哈希的报告不得进入放行路径（AC-154/c1）"))
        return None
    try:
        current = review_store.read_registered(root, artifact["kind"], artifact["id"], artifact["rev"])
    except review_store.StoreError as exc:
        _stale(findings, exc.path, f"{exc.detail}；读不到已注册字节就判不了是否 stale，结论作废")
        return None
    if current["sha256"] != artifact["sha256"]:
        _stale(findings, "/input/artifact/sha256", f"评审后制品字节改了：报告绑定 sha256={artifact['sha256']}，当前 {current['label']} 是 {current['sha256']}；结论作废、必须重审（AC-154/c2）")
    elif current["bytes_len"] != artifact["bytes_len"]:
        _stale(findings, "/input/artifact/bytes_len", f"报告绑定 bytes_len={artifact['bytes_len']}，当前 {current['label']} 是 {current['bytes_len']}：同哈希不同长度不成立，按 stale 处理")
    return current

#: 有账本注册事件的制品 kind；其余 kind（如 milestones）没有 ``*_hash`` 事件口径。
_EVENT_KINDS = ("prd", "arch", "drawing")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")

def _event_registrations(root: str | Path, kind: str, artifact_id: str, *, events: Iterable[Mapping[str, Any]] | None = None) -> dict[int, str]:
    """从已验证账本取 ``(kind,id)`` 的注册事实（revision → 内容哈希）；冲突或坏形状抛 StoreError。"""
    event_type, id_key, hash_key = review_store._EVENT_TYPE.get(kind), review_store._ID_KEY.get(kind), review_store._HASH_KEY.get(kind)
    if event_type is None or id_key is None or hash_key is None:
        raise review_store.StoreError("E_FIELD_OUT_OF_RANGE", f"{kind} 没有账本注册事件口径", path="/input/pins")
    try:
        if events is None:
            events = Ledger(Path(root)).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise review_store.StoreError("E_FIELD_MISSING", f"账本不可读/不可验证（{type(exc).__name__}: {exc}）：注册事实无从确认", path="/input/pins") from exc
    facts: dict[int, str] = {}
    for event in events:
        if event.get("type") != event_type:
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping) or payload.get(id_key) != artifact_id:
            continue
        revision, digest = payload.get("revision"), payload.get(hash_key)
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise review_store.StoreError("E_FIELD_MISSING", f"账本 {event_type} 的 revision 不合法：{revision!r}", path="/input/pins")
        if not isinstance(digest, str) or _HEX64.fullmatch(digest) is None:
            raise review_store.StoreError("E_FIELD_MISSING", f"账本 {event_type} 缺 64 位 {hash_key}：注册事实不可核", path="/input/pins")
        if revision in facts and facts[revision] != digest:
            raise review_store.StoreError("E_FIELD_MISSING", f"账本 {event_type} 对 {artifact_id} rev{revision} 有冲突哈希（{facts[revision]} 与 {digest}）：注册事实矛盾", path="/input/pins")
        facts[revision] = digest
    return facts

def _event_kind_present(root: str | Path, kind: str, *, events: Iterable[Mapping[str, Any]] | None = None) -> bool:
    """区分整类尚未注册的离线根与只能拿投影自证的对象。"""
    event_type = review_store._EVENT_TYPE.get(kind)
    if event_type is None:
        return False
    return any(isinstance(event, Mapping) and event.get("type") == event_type for event in (Ledger(Path(root)).verified_events() if events is None else events))

def _parse_md_block(root: str | Path, kind: str, path_hint: Any, aid: Any, rev: Any, expected_hash: str | None = None) -> dict[str, Any] | None:
    if not isinstance(path_hint, str) or not path_hint.endswith(".md"):
        return None
    parser = arch_schema.parse if kind == "arch" else drawing_parse.parse_document
    try:
        blk, probs = parser((Path(root) / path_hint).read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        return None
    if blk is None or probs or blk.get("revision") != rev or blk.get("arch_id" if kind == "arch" else "drawing_id") != aid:
        return None
    if expected_hash is not None and kind == "drawing":
        try:
            if drawing_registry.drawing_hash(blk) != expected_hash:
                return None
        except (TypeError, ValueError, KeyError):
            return None
    return blk

def _prd_machine(root, prd_id, revision, *, session=None):
    """已注册 PRD 的机器块（门判定路径用；文档评审路径走会话）。"""
    operation = session if isinstance(session, SnapshotSession) else open_operation(root)
    return _snap_block(operation, "prd", prd_id, revision)

def _arch_block(root, arch_id, revision, *, session=None):
    """已注册 ARCH 机器块（门判定路径用；文档评审路径走会话）。"""
    operation = session if isinstance(session, SnapshotSession) else open_operation(root)
    snap, findings = operation.verified_snapshot(("arch", arch_id, revision), {"role": "registered"})
    return snap.block if (snap is not None and not findings) else None

def _registered_drawing_hash(
    root: str | Path, aid: str, rev: int, *, events: Iterable[Mapping[str, Any]] | None = None,
) -> tuple[str | None, bool]:
    """返回 ``(已登记 drawing_hash, 账本/注册表健康)``；冲突或不可读返回 ``(None, False)``。"""
    try:
        facts = _event_registrations(root, "drawing", aid, events=events)
    except review_store.StoreError:
        return None, False
    try:
        entry = drawing_registry.find_entry(drawing_registry.load_registry(root), aid, rev)
    except (RuntimeError, OSError, ValueError):
        return None, False
    entry_hash = entry.get("drawing_hash") if isinstance(entry, Mapping) else None
    if rev in facts:
        if entry is not None and entry_hash != facts[rev]:
            return None, False
        return facts[rev], True
    if entry is None:
        return None, True
    return (entry_hash, True) if isinstance(entry_hash, str) and _HEX64.fullmatch(entry_hash) else (None, False)

def _block_for(root: str | Path, kind: Any, aid: Any, rev: Any, path_hint: Any = None, *, require_text: bool = False) -> dict[str, Any] | None:
    if not (isinstance(aid, str) and isinstance(rev, int) and not isinstance(rev, bool)):
        return None
    if kind == "prd": return _prd_machine(root, aid, rev)
    if kind == "arch": return _arch_block(root, aid, rev) or _parse_md_block(root, "arch", path_hint, aid, rev)
    if kind == "drawing":
        snap = _read_json(Path(root) / "drawings" / f"{aid}.rev{rev}.json")
        if require_text:
            reg_hash, ok = _registered_drawing_hash(root, aid, rev)
            if not ok:
                return None
            if reg_hash is not None:
                if isinstance(snap, dict) and (snap.get("drawing_id") != aid or snap.get("revision") != rev or snap.get("drawing_hash") != reg_hash):
                    return None
                return drawing_registry._registered_text_block(root, aid, rev, reg_hash) or _parse_md_block(root, "drawing", path_hint, aid, rev, reg_hash)
            if snap is not None:
                return None
            return _parse_md_block(root, "drawing", path_hint, aid, rev)
        if isinstance(snap, dict):
            return snap
        return _parse_md_block(root, "drawing", path_hint, aid, rev)
    return None

def _check_pins(
    root: str | Path, pins: Any, findings: list[dict[str, str]], *,
    require_events: bool = False, pin_only: bool = False, artifact: Mapping[str, Any] | None = None,
) -> None:
    """上游 pin 判定：注册事实核对后统一经 ``slice_digest.verify_upstream_pin`` 判切片等价。"""
    if not isinstance(pins, list):
        findings.append(_finding("E_FIELD_MISSING", "/input/pins", "input.pins 必须是数组（没有上游也要写 []）"))
        return
    if pin_only and not pins:
        findings.append(_finding("E_FIELD_MISSING", "/input/pins", "pin-only 评审必须提供上游 pin"))
        return
    c_kind = artifact.get("kind") if isinstance(artifact, Mapping) else None
    for index, pin in enumerate(pins):
        path = f"/input/pins/{index}"
        if pin_only and (problem := explicit_pin_problem(pin)) is not None:
            findings.append(_finding("E_TYPE_MISMATCH", path, problem))
            continue
        if not isinstance(pin, Mapping):
            findings.append(_finding("E_TYPE_MISMATCH", path, "每条 pin 必须是对象"))
            continue
        if missing := [k for k in ("kind", "id", "rev", "hash") if k not in pin]:
            findings.append(_finding("E_FIELD_MISSING", path, f"pin 缺 {missing}：上游绑定必须是 (kind,id,rev,hash)"))
            continue
        kind, pid, prev, phash = pin["kind"], pin["id"], pin["rev"], pin["hash"]
        if kind == "milestones":
            if pid != review_store.PLAN_ID:
                _stale(findings, path, f"milestones pin 的 id 必须是 {review_store.PLAN_ID!r}，实际 {pid!r}：对象身份不成立，结论作废")
                continue
            try:
                latest_ms = slice_digest.latest_milestone_event(Ledger(Path(root)).verified_events())
            except (OSError, RuntimeError, ValueError, TypeError):
                latest_ms = None
            if not slice_digest.verify_upstream_pin("milestones", {"id": pid, "rev": prev, "hash": phash}, latest_ms, {"full": True, "pin_only": pin_only}).equivalent:
                _stale(findings, path,
                       f"pin 指向的 {kind} {pid} 没有账本确认事件：上游事实不存在，结论作废" if latest_ms is None
                       else "账本 milestones.confirmed 缺 plan_digest 或残缺/冲突：里程碑绑定不可核，结论作废" if not latest_ms.get("plan_digest") or latest_ms.get("revision") is None
                       else f"pin 钉的是 {pid} rev{prev}，账本当前确认版本是 rev{latest_ms['revision']}：上游已升版，结论作废（AC-154/c2）" if prev != latest_ms.get("revision")
                       else f"pin.hash={phash} 与账本 milestones.confirmed plan_digest={latest_ms['plan_digest']} 不符：上游内容变了，结论作废")
            continue
        if kind not in slice_digest.KINDS:
            _stale(findings, path, f"未知 pin kind {kind!r}（{slice_digest.verify_upstream_pin(kind, None, None, {}).reason}）：上游事实不可核，结论作废")
            continue
        try:
            facts = _event_registrations(root, kind, pid)
        except review_store.StoreError as exc:
            _stale(findings, path, f"{exc.detail}：上游 pin 的事实必须来自账本注册事件，结论作废")
            continue
        if not facts and (require_events or _event_kind_present(root, kind)):
            _stale(findings, path, f"pin 指向的 {kind} {pid} 没有账本注册事件，投影/快照不能单独证明它已注册，评审输入不成立")
            continue
        latest = max(facts) if facts else review_store.latest_revision(root, kind, pid)
        if latest is None:
            _stale(findings, path, f"pin 指向的 {kind} {pid} 没有已注册版本：上游事实不存在，评审输入不成立")
            continue
        if facts and prev not in facts:
            _stale(findings, path, f"pin 钉的是 {pid} rev{prev}，账本当前注册版本是 rev{latest}：该版本没有账本注册事件，结论作废（AC-154/c2）")
            continue
        try:
            pinned_hash = review_store.registered_content_hash(root, kind, pid, prev)
        except review_store.StoreError as exc:
            _stale(findings, path, f"{exc.detail}：上游内容哈希无从复核，结论作废")
            continue
        if facts and pinned_hash != facts[prev]:
            _stale(findings, path, f"注册投影 {pinned_hash} 与账本事件 {facts[prev]} 不符：注册事实矛盾")
            continue
        if pinned_hash != phash:
            _stale(findings, path, f"pin.hash={phash} 与{'账本' if facts else '当前'} {kind} {pid} rev{prev} 的内容哈希 {pinned_hash} 不符：上游内容变了，结论作废")
            continue
        latest_block = None
        try:
            l_hash = pinned_hash if prev == latest else review_store.registered_content_hash(root, kind, pid, latest)
            if not facts or l_hash == facts[latest]:
                latest_block = _block_for(root, kind, pid, latest)
        except review_store.StoreError:
            latest_block = None
        need_text = c_kind == "drawing" and kind == "arch" and not pin_only
        cross_drawing = c_kind == "drawing" and kind == "drawing" and not pin_only and pid != artifact.get("id")
        if cross_drawing:
            c_block, _ = _drawing_dependencies(root, artifact.get("id"), artifact.get("rev"), artifact.get("path"))
        else:
            c_block = _block_for(root, c_kind, artifact.get("id"), artifact.get("rev"), artifact.get("path"), require_text=need_text) if isinstance(artifact, Mapping) else None
        sub = None if ((need_text or cross_drawing) and c_block is None) else slice_digest.consumer_subscription(c_kind, c_block, kind, pid, pin_only=pin_only)
        verdict = slice_digest.verify_upstream_pin(kind, _block_for(root, kind, pid, prev), latest_block, sub)
        if not verdict.equivalent:
            msg = (f"pin 钉的是 {pid} rev{prev}，{'账本当前' if facts else '当前'}注册版本是 rev{latest}：上游已升版且切片不等价（{verdict.reason}），结论作废（AC-154/c2）"
                   if prev != latest else f"pin 指向的 {pid} rev{prev} 切片校验未通过（{verdict.reason}）：订阅或快照不可核，结论作废（AC-154/c2）")
            _stale(findings, path, msg)

def _is_path_label(label: str) -> bool:
    """材料 label 必须是仓库相对路径（能重新读出字节）；逻辑名不算绑定。"""
    if not isinstance(label, str) or not label.strip():
        return False
    if "/" in label or "\\" in label:
        return True
    return label.endswith(_PATH_SUFFIXES)

def _check_artifact_content(root: str | Path, artifact: Mapping[str, Any], findings: list[dict[str, str]]) -> None:
    """从注册事实复核被评制品内容与事件冲突（不拿当前文件自证）。"""
    if artifact.get("kind") in _EVENT_KINDS:
        try: _event_registrations(root, artifact["kind"], artifact["id"])
        except review_store.StoreError as exc:
            _stale(findings, "/input/artifact", f"被评制品的注册事实不可核（{exc.detail}）：当前文件不能自证是注册内容"); return
    try: review_store.registered_content_hash(root, artifact["kind"], artifact["id"], artifact["rev"])
    except review_store.StoreError as exc: _stale(findings, "/input/artifact", f"已注册内容哈希复核失败：{exc.detail}；当前文件不能自证是注册内容")

def _drawing_dependencies(
    root: str | Path, aid: Any, rev: Any, path_hint: Any,
) -> tuple[Mapping[str, Any] | None, list[tuple[str, int | None]]]:
    if not (isinstance(aid, str) and isinstance(rev, int) and not isinstance(rev, bool)):
        return None, []
    try:
        events = Ledger(Path(root)).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None, []
    reg_hash, healthy = _registered_drawing_hash(root, aid, rev, events=events)
    if not healthy:
        return None, []
    has_events = _event_kind_present(root, "drawing", events=events)
    block = None
    if has_events and reg_hash is not None:
        for event in events:
            if event.get("type") == "drawing.validated" and (event["payload"].get("drawing_id"), event["payload"].get("revision")) == (aid, rev):
                projection, _ = drawing_registry._artifact_matches(root, event["payload"])
                if projection is None:
                    return None, []
                if (targets := slice_digest.drawing_cross_refs(projection))[1]:
                    return projection, targets[0]
                break
    if not has_events:
        block = _read_json(Path(root) / "drawings" / f"{aid}.rev{rev}.json")
        if block is not None and ((block.get("drawing_id"), block.get("revision")) != (aid, rev) or (reg_hash is not None and block.get("drawing_hash") != reg_hash)):
            return None, []
    if block is None and reg_hash is not None:
        block = drawing_registry._registered_text_block(root, aid, rev, reg_hash)
    block = block or _parse_md_block(root, "drawing", path_hint, aid, rev, reg_hash)
    if block is not None:
        targets, ok = slice_digest.drawing_cross_refs(block)
        if ok:
            return block, targets
    return None, []

def _extra_drawing_pins(
    root: str | Path, block: Mapping[str, Any] | None, declared_pins: Any, findings: list[dict[str, str]],
    *, aid: Any = None, rev: Any = None, path_hint: Any = None,
) -> list[dict[str, Any]]:
    verified, targets = _drawing_dependencies(root, aid, rev, path_hint)
    if verified is None:
        msg = ("读不到消费图纸机器块：跨图 ref / depends_on 必需上游 pin 不可核"
               if not isinstance(block, Mapping)
               else "图纸跨图依赖字段缺失、形状非法或目标版本冲突，且无法从匹配正文恢复：必需上游 pin 不可核")
        findings.append(_finding("E_FIELD_MISSING", "/input/pins", msg))
        return []
    return resolve_cross_drawing_pins(open_operation(root), targets, declared_pins, findings)

def _required_pins(
    root: str | Path, artifact: Mapping[str, Any], findings: list[dict[str, str]], *, pins: Any = None,
) -> list[dict[str, Any]]:
    """从已注册制品内容取完整上游 pin（含图纸跨图 ref / depends_on）。"""
    try:
        base = review_store.registered_upstream_pins(root, artifact["kind"], artifact["id"], artifact["rev"])
    except (review_store.StoreError, KeyError, TypeError, ValueError) as exc:
        findings.append(_finding("E_FIELD_MISSING", "/input/pins", f"读不出已注册制品的上游 pin（{getattr(exc, 'detail', exc)}）：输入绑定不成立"))
        return []
    if artifact.get("kind") == "drawing":
        blk = _block_for(root, "drawing", artifact.get("id"), artifact.get("rev"), artifact.get("path"))
        base = list(base) + _extra_drawing_pins(root, blk, pins, findings, aid=artifact.get("id"), rev=artifact.get("rev"), path_hint=artifact.get("path"))
    return base

def _required_pin_missing(required: Mapping[str, Any], pins: Any, findings: list[dict[str, str]]) -> None:
    declared = {(pin["kind"], pin["id"], pin["rev"], pin["hash"]) for pin in (pins if isinstance(pins, list) else []) if isinstance(pin, Mapping) and explicit_pin_problem(pin) is None}
    if (required["kind"], required["id"], required["rev"], required["hash"]) not in declared:
        findings.append(_finding("E_FIELD_MISSING", "/input/pins", f"上游 pin 缺失或被改：已注册制品声明的 {required['id']} rev{required['rev']}（{required['hash']}）不在报告的 pins 里；删 pin 不能绕过上游 stale（AC-154/c2）"))

def _check_materials(root: str | Path, materials: Any, findings: list[dict[str, str]]) -> None:
    """材料清单哈希：每个 label 都必须是仓库相对路径，重新读字节核对。"""
    if not isinstance(materials, Mapping) or not materials:
        findings.append(_finding("E_FIELD_MISSING", "/input/materials", "input.materials 必须是非空对象（材料清单 label→sha256）"))
        return
    root_path = Path(root)
    for label in sorted(materials):
        expected = materials[label]
        if not _is_path_label(label):
            findings.append(_finding("E_FIELD_MISSING", f"/input/materials/{label}", f"材料 label {label!r} 不是仓库相对路径：材料哈希必须绑到能复核的字节，只写逻辑名不算绑定"))
            continue
        relative = label.replace("\\", "/")
        if relative.startswith("/") or ":" in relative or ".." in relative.split("/"):
            _stale(findings, f"/input/materials/{label}", f"材料 {label!r} 不是仓库相对 POSIX 路径：材料哈希必须绑到可复核的文件")
            continue
        try:
            data = (root_path / relative).read_bytes()
        except OSError as exc:
            _stale(findings, f"/input/materials/{label}", f"材料 {label} 读不到（{exc}）：清单里有、盘上没有，输入不成立")
            continue
        if (digest := sha256_hex(data)) != expected:
            _stale(findings, f"/input/materials/{label}", f"材料 {label} 的 sha256={digest} 与报告绑定的 {expected} 不符：材料清单在评审后改过，结论作废")

def _check_coverage(scope: dict[str, list[str]], coverage: dict[str, list[str]], findings: list[dict[str, str]]) -> None:
    """对 ``scope`` 逐项核 coverage；缺一项就拒（不用报告自证）。"""
    for field in review_schema.COVERAGE_FIELDS:
        covered = set(coverage.get(field) or [])
        for item in sorted(set(scope.get(field) or [])):
            if item not in covered:
                findings.append(_finding("E_FIELD_MISSING", f"/coverage/{field}", f"scope 的 {item} 没有被 coverage 覆盖：必须逐项覆盖锚点 / REQ / AC / task（AC-154/c3）"))

def bind_inputs(root: str | Path, report: Any, scope: Any = None) -> dict[str, Any]:
    """绑定输入、判 stale、核 coverage；返回固定结构（不抛异常给调用方）。"""
    findings: list[dict[str, str]] = []
    result: dict[str, Any] = {"ok": False, "stale": False, "code": "", "findings": findings, "input": None, "coverage": None}
    problems, _canonical = review_schema.validate_report(report)
    if problems:
        findings.extend(problems)
        result["code"] = findings[0]["code"]
        return result
    assert isinstance(report, dict)
    scope_view, scope_problems = _scope_view(scope)
    if scope_problems:
        findings.extend(scope_problems)
        result["code"] = findings[0]["code"]
        return result
    assert scope_view is not None
    if not any(scope_view.values()):
        findings.append(_finding("E_FIELD_MISSING", "/scope", "scope 四个面全空：coverage 无从逐项核对；不拿报告里的 coverage 自证覆盖"))
        result["code"] = findings[0]["code"]
        return result
    input_value = report["input"]
    if input_value["rubric"] != review_schema.RUBRIC:
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/input/rubric", f"rubric 版本必须是 {review_schema.RUBRIC}，实际 {input_value['rubric']!r}：rubric 也是输入，不能只信报告声明"))
    if _check_artifact(root, input_value["artifact"], findings) is not None:
        _check_artifact_content(root, input_value["artifact"], findings)
    for required in _required_pins(root, input_value["artifact"], findings, pins=input_value["pins"]):
        _required_pin_missing(required, input_value["pins"], findings)
    _check_pins(root, input_value["pins"], findings, artifact={k: input_value["artifact"].get(k) for k in ("kind", "id", "rev", "path")} if isinstance(input_value.get("artifact"), Mapping) else None)
    _check_materials(root, input_value["materials"], findings)
    coverage = _coverage_view(report["coverage"])
    _check_coverage(scope_view, coverage, findings)
    stale = any(item["code"] == "E_REVIEW_RECORD_STALE" for item in findings)
    result.update({"ok": not findings and not stale, "stale": stale, "code": findings[0]["code"] if findings else "", "input": report["input"], "coverage": coverage})
    return result

# T10/T11：评审题面机器事实（REQ-132…REQ-136；判定全在 review_rubric，纯读无墙钟）

#: 报告里题面段的容器键（与 ``review_schema.OPTIONAL_REPORT_FIELDS`` 同一处）。
RUBRIC_FIELD = "rubric"

# 证据解析（委托 review_rubric 的唯一实现）

def evidence_refs(items: Any) -> dict[str, list[str]]:
    """把 finding 的 ``evidence`` 解析成锚点/REQ/AC/task 引用（委托 review_rubric）。"""
    return review_rubric.parse_evidence(items)

evidence_problems = review_rubric.evidence_problems

def _merge_problems(result: Mapping[str, Any], problems: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """把机器事实的读取缺口并进题面结果：**保留原 payload**，错误码排最前。"""
    extra = [dict(item) for item in problems if isinstance(item, Mapping)]
    if not extra:
        return dict(result)
    merged = extra + list(result.get("findings") or [])
    blocking = [item for item in merged if item["severity"] == "block"]
    return {"ok": not blocking, "code": blocking[0]["code"] if blocking else "", "findings": merged, "payload": dict(result.get("payload") or {})}

# 图纸：scope 的 AC 与四问接线

def drawing_ac_refs(drawing_block: Any) -> list[str]:
    """图纸 ``scope.ac_refs``（评审必须逐条覆盖的 AC 集合）。"""
    scope = drawing_block.get("scope") if isinstance(drawing_block, Mapping) else None
    refs = scope.get("ac_refs") if isinstance(scope, Mapping) else None
    return sorted({item for item in refs or [] if isinstance(item, str)})

def check_drawing_review(report: Any, drawing_block: Any = None, *, arch: Any = None, sandbox: bool = False) -> dict[str, Any]:
    """图纸四问的 service 入口：AC 集合从图纸 scope 读，判定在 rubric。"""
    return review_rubric.drawing_four(report, drawing_block, ac_refs=drawing_ac_refs(drawing_block), sandbox=sandbox, arch=arch)

# ---- R33：机器事实适配入口（读一次操作，再由 doc_facts 派生） ----

load_snapshot = doc_snapshot.load_snapshot
shard_line_maps = doc_delta.shard_line_maps
_parse_doc_block = doc_snapshot.parse_doc_block
_text_info = doc_materials.text_info
_SnapStore = SnapshotSession
_facts_problem = doc_facts.facts_problem

def open_operation(root, candidate=None):
    """公开的操作工厂（测试与适配入口共用；只有它能建会话）。"""
    return doc_snapshot.open_operation(root, candidate)

def latest_drawings(operation) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """每张图纸的最新已注册快照（注册表与 drawing.validated 都来自本操作的同一份视图）。"""
    problems: list[dict[str, str]] = []
    try:
        entries = review_store.registry_entries(operation.registry("drawing"), "drawing")
    except review_store.StoreError as exc:
        return [], [doc_facts.facts_problem("drawings/REGISTRY.json", f"图纸注册表读不了（{exc.detail}）：影响面与 ARCH 候选集算不出，不得按“没有图纸”放行")]
    registered: dict[str, int] = {}
    for entry in entries:
        drawing_id, revision = entry.get("drawing_id"), entry.get("revision")
        if not isinstance(drawing_id, str) or not drawing_id or not is_int(revision):
            problems.append(doc_facts.facts_problem("drawings/REGISTRY.json", f"注册条目形状坏（drawing_id/revision）：{entry!r}"))
            continue
        registered[drawing_id] = max(registered.get(drawing_id, -1), revision)
    try:
        events = operation.events()
    except review_store.StoreError as exc:
        return [], [doc_facts.facts_problem("/ledger", f"账本读不了（{exc.detail}）：图纸最新版本无法与 drawing.validated 核对，影响面不可信")]
    validated: dict[str, int] = {}
    for event in events:
        payload = event.get("payload") if event.get("type") == "drawing.validated" else None
        if isinstance(payload, Mapping) and isinstance(did := payload.get("drawing_id"), str) and did and is_int(rev := payload.get("revision")):
            validated[did] = max(validated.get(did, -1), rev)
    for drawing_id, revision in sorted(validated.items()):
        projected = registered.get(drawing_id)
        if projected is None:
            problems.append(doc_facts.facts_problem("drawings/REGISTRY.json", f"账本有 {drawing_id} rev{revision} 的 drawing.validated，但注册表没有它的任何已注册版本：影响面会被缩小"))
        elif projected != revision:
            problems.append(doc_facts.facts_problem("drawings/REGISTRY.json", f"{drawing_id} 账本最新是 rev{revision}，注册投影最新却是 rev{projected}：注册投影落后/不一致，影响面会被旧版掩盖"))
    blocks: list[dict[str, Any]] = []
    for drawing_id, revision in sorted(registered.items()):
        label = f"drawings/{drawing_id}.rev{revision}.json"
        result = operation.read_once(label)
        if result.status == "io_error":
            problems.append(doc_facts.facts_problem(label, f"已注册图纸 {drawing_id} rev{revision} 读取失败（{result.detail}）：I/O 故障不得降级为缺件，影响面不得按旧版放行"))
            continue
        if result.raw is None:
            problems.append(doc_facts.facts_problem(label, f"已注册图纸 {drawing_id} rev{revision} 的快照读不了/不存在：影响面不能漏算，候选集也不能缺项"))
            continue
        try:
            operation.content_hash("drawing", drawing_id, revision, result.raw, path=label)
            data = json.loads(result.raw.decode("utf-8"))
        except (review_store.StoreError, UnicodeError, ValueError) as exc:
            problems.append(doc_facts.facts_problem(label, f"已注册图纸 {drawing_id} rev{revision} 的快照与账本 drawing_hash/json_hash 不符（{getattr(exc, 'detail', exc)}）：投影被篡改，影响面与候选集不可信"))
            continue
        if not isinstance(data, dict):
            problems.append(doc_facts.facts_problem(label, f"已注册图纸 {drawing_id} rev{revision} 的快照不是对象：影响面不能漏算，候选集也不能缺项"))
            continue
        blocks.append(data)
    return blocks, problems

coverage_documents = doc_snapshot.coverage_documents

def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None

def _check_milestones_shape(block: Mapping[str, Any], findings: list[dict[str, str]]) -> bool:
    before, seen_ids = len(findings), set()
    if not isinstance(block.get("prd"), Mapping): findings.append(_finding("E_FIELD_MISSING", "/prd", "里程碑候选缺少 prd 对象"))
    if not isinstance(ms_raw := block.get("milestones"), list) or not ms_raw: findings.append(_finding("E_FIELD_MISSING", "/milestones", "里程碑候选缺少非空 milestones 数组")); return False
    for idx, m in enumerate(ms_raw):
        if not isinstance(m, Mapping) or not isinstance(mid := m.get("id"), str) or not mid.strip(): findings.append(_finding("E_FIELD_MISSING", f"/milestones/{idx}", "里程碑条目必须是含非空 id 的对象")); continue
        if mid in seen_ids: findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"/milestones/{idx}/id", f"里程碑 id 重复: {mid}"))
        seen_ids.add(mid)
        for fld in ("req_refs", "after"):
            if fld not in m or (fld == "req_refs" and m[fld] == []): findings.append(_finding("E_FIELD_MISSING", f"/milestones/{idx}/{fld}", f"里程碑缺少非空必填字段 {fld}"))
            elif not isinstance(m[fld], list) or not all(isinstance(x, str) and bool(x.strip()) for x in m[fld]): findings.append(_finding("E_TYPE_MISMATCH", f"/milestones/{idx}/{fld}", f"里程碑 {fld} 必须是非空字符串数组"))
    return len(findings) == before

def item_digests(kind: str, block: Mapping[str, Any] | None) -> dict[tuple[str, str], str]:
    """每个业务对象的相关输入原文摘要（只由已验机器块计算）。"""
    if not isinstance(block, Mapping): return {}
    digests: dict[tuple[str, str], str] = {}
    def _ls(x): return [v for v in x if isinstance(v, str)] if isinstance(x, list) else []
    if kind == "prd":
        digests.update({("req_refs", r["req_id"]): d for r in (block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str) and (d := slice_digest.req_slice_digest(block, [r["req_id"]]))})
        digests.update({("ac_refs", a["ac_id"]): d for a in (block.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str) and (d := slice_digest.req_slice_digest(block, (), [a["ac_id"]]))})
    elif kind == "arch":
        comps, mods, adrs = [c for c in (block.get("components") if isinstance(block.get("components"), list) else ()) if isinstance(c, Mapping)], [m for m in (block.get("modules") if isinstance(block.get("modules"), list) else ()) if isinstance(m, Mapping)], [a for a in (block.get("adrs") if isinstance(block.get("adrs"), list) else ()) if isinstance(a, Mapping)]
        for r in {req for c in comps for req in _ls(c.get("req_refs"))}:
            rel_c = [c for c in comps if r in _ls(c.get("req_refs"))]; cids = {c["id"] for c in rel_c if isinstance(c.get("id"), str)}; rel_m = [m for m in mods if isinstance(m.get("component"), str) and m["component"] in cids]; mids = {m["id"] for m in rel_m if isinstance(m.get("id"), str)}
            digests[("req_refs", r)] = sha256_hex(canonical_bytes({"components": rel_c, "modules": rel_m, "layers": block.get("layers") or [], "adrs": [a for a in adrs if r in _ls(a.get("req_refs")) or bool(set(_ls(a.get("components"))) & cids) or bool(set(_ls(a.get("modules"))) & mids)]}))
    elif kind == "milestones":
        is_plan, ms_ls = block.get("schema") == doc_facts.PLAN_SCHEMA, (block.get("milestones") if isinstance(block.get("milestones"), list) else ())
        rmap = block["requirement_milestone"] if (is_plan and isinstance(block.get("requirement_milestone"), Mapping)) else {r: m["id"] for m in ms_ls if isinstance(m, Mapping) and isinstance(m.get("id"), str) for r in _ls(m.get("req_refs"))}
        by_mid: dict[str, set[str]] = {}
        for req, mid in rmap.items():
            if isinstance(req, str) and isinstance(mid, str): by_mid.setdefault(mid, set()).add(req)
        for m in ms_ls:
            if isinstance(m, Mapping) and isinstance(mid := m.get("id"), str):
                reqs = sorted(by_mid.get(mid, ()))
                digests.update({("req_refs", r): sha256_hex(canonical_bytes({"id": mid, "scope": (m.get("scope", "") if is_plan else m.get("title", "")), "after": _ls(m.get("after")), "from_state": m.get("from_state", ""), "to_state": m.get("to_state", ""), "req_refs": reqs})) for r in reqs})
    elif kind == "drawing":
        biz = lambda t: {**t, "traces": {k: v for k, v in t["traces"].items() if k != "prd"}} if isinstance(t.get("traces"), Mapping) else dict(t); tasks = [t for t in (block.get("tasks") or ()) if isinstance(t, Mapping)]
        digests.update({("tasks", t["task_id"]): sha256_hex(canonical_bytes(biz(t))) for t in tasks if isinstance(t.get("task_id"), str)})
        for fld in ("req_refs", "ac_refs"):
            digests.update({(fld, it): sha256_hex(canonical_bytes([biz(t) for t in tasks if isinstance(t.get("traces"), Mapping) and it in _ls(t["traces"].get(fld))])) for it in {x for t in tasks if isinstance(t.get("traces"), Mapping) for x in _ls(t["traces"].get(fld))}})
    return digests

def _cached_item_digests(cache: dict[int, dict[tuple[str, str], str]], revision: int, kind: str, block: Mapping[str, Any]) -> dict[tuple[str, str], str]:
    if revision not in cache:
        cache[revision] = item_digests(kind, block)
    return cache[revision]

def _snap_block(operation, kind: str, aid: str, rev: int, *, role: str = "registered", pin_hash: Any = None) -> dict[str, Any] | None:
    snap, sf = operation.verified_snapshot((kind, aid, rev), {"role": role, **({"pin_hash": pin_hash} if is_hex64(pin_hash) else {})})
    return snap.block if (snap is not None and not sf) else None

def plan_state(operation) -> dict[str, Any]:
    info = operation.plan()
    if info["status"] == "io_error":
        return {**info, "error": _facts_problem(PLAN_PATH, f"计划文件读取失败（{info['detail']}）：I/O 故障不得当成缺件，机器事实不可核")}
    return info

def prd_omission_candidates(root: str | Path, *, session: Any = None) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """机器候选集 + 读取缺口（同一会话内读盘）：锚点判 prd 但注册 PRD 里没有对应 REQ。"""
    operation = session if isinstance(session, SnapshotSession) else open_operation(root)
    plan = plan_state(operation)
    if plan.get("error"): return [], [plan["error"]]
    pin = doc_facts.plan_pin(plan["data"] or {}, "prd")
    if pin is None: return [], [_facts_problem(PLAN_PATH, "计划缺 prd pin：读不到已注册 PRD，候选集算不出（不能按没有遗漏放行）")]
    snap, sf = operation.verified_snapshot(("prd", *pin), {"role": "registered"})
    if snap is None or sf: return [], [_facts_problem(f"prd/{pin[0]}.rev{pin[1]}.json", f"已注册 PRD {pin[0]} rev{pin[1]} 读不到：候选集算不出")]
    documents, read_problems = coverage_documents(operation)
    candidates, fact_problems = doc_facts.prd_omissions(snap.block or {}, documents)
    return candidates, [*read_problems, *fact_problems]

def prd_baseline(root: str | Path, report: Any, omissions: Iterable[Any] | None = None) -> dict[str, Any]:
    """PRD baseline 的 service 入口：候选集从机器事实算，六问判定在 rubric。"""
    problems: list[dict[str, str]] = []
    if omissions is None: candidates, problems = prd_omission_candidates(root)
    else: candidates = list(omissions)
    result = review_rubric.prd_baseline(report, candidates)
    result["payload"]["machine_candidates"] = candidates
    return _merge_problems(result, problems)

def prd_delta_level(root: str | Path, artifact: str) -> str:
    """机器档位：PRD delta 的五档（从账本 stage 折出来；无架构返回 ``""``）。"""
    return review_rubric.delta_level(review_model.stage(root, "prd", artifact))

def verified_impact_inputs(operation) -> dict[str, Any]:
    """影响面所需的已验输入：图纸快照、计划首读结果与 ARCH 机器块。"""
    drawings, problems = latest_drawings(operation)
    plan = plan_state(operation)
    if plan.get("error"): problems.append(plan["error"])
    arch_block, pinned = None, doc_facts.plan_pin(plan["data"] or {}, "arch")
    if pinned is not None:
        snap, sf = operation.verified_snapshot(("arch", *pinned), {"role": "registered"})
        if sf:
            problems.extend(sf)
        elif snap is None:
            problems.append(_facts_problem("arch/", f"已注册 ARCH {pinned[0]} rev{pinned[1]} 读不到：组件影响面算不出"))
        else:
            arch_block = snap.block
    return {"drawings": drawings, "plan": plan["data"] or {}, "arch": arch_block, "problems": problems}

def prd_delta_impact(root: str | Path, changed_reqs: Iterable[str], removed_reqs: Iterable[str], level: str, *, session: Any = None) -> dict[str, Any]:
    """delta 影响面：从注册事实算图纸 / 里程碑 / ARCH 组件与已实现代码（同一会话内读盘）。"""
    operation = session if isinstance(session, SnapshotSession) else open_operation(root)
    return doc_facts.prd_delta_impact(verified_impact_inputs(operation), list(changed_reqs), list(removed_reqs), level)

def check_prd_delta(root: str | Path, report: Any, artifact: str | None = None) -> dict[str, Any]:
    """PRD delta 的 service 入口：档位读账本、影响面读注册事实，判定在 rubric。"""
    if artifact is None:
        r_in = report.get("input") if isinstance(report, Mapping) else None
        r_art = r_in.get("artifact") if isinstance(r_in, Mapping) else None
        artifact = r_art["path"] if isinstance(r_art, Mapping) and isinstance(r_art.get("path"), str) else ""
    operation = open_operation(root)
    try: level = review_rubric.delta_level(review_model.stage_from_events(operation.events(), "prd", artifact))
    except review_store.StoreError as exc:
        return _merge_problems({"findings": [], "payload": {}}, [review_rubric.finding("E_RUBRIC_FACTS_UNREADABLE", "/ledger", f"账本/注册表读不了（{exc.code}: {exc.detail}）：算不出档位，delta 不得放行")])
    delta = report.get("rubric") if isinstance(report, Mapping) else None
    delta = delta.get("delta") if isinstance(delta, Mapping) else None
    diff = delta.get("diff") if isinstance(delta, Mapping) else None
    added, removed, changed = review_rubric.diff_requirements(diff)
    impact = prd_delta_impact(root, changed, removed, level, session=operation)
    problems = [item for item in impact.get("problems") or [] if isinstance(item, Mapping)]
    impact = {key: value for key, value in impact.items() if key != "problems"}
    result = review_rubric.prd_delta(report, level=level, impact=impact)
    result = _merge_problems(result, problems)
    result["payload"].update({"impact": impact, "diff_added": added})
    return result

def arch_candidates(root: str | Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """从注册事实算 ARCH 候选集；读不到事实时返回读取缺口（fail-closed）。"""
    operation = open_operation(root)
    plan = plan_state(operation)
    if plan.get("error"): return [], [plan["error"]]
    prd_pin, arch_pin = doc_facts.plan_pin(plan["data"] or {}, "prd"), doc_facts.plan_pin(plan["data"] or {}, "arch")
    if prd_pin is None or arch_pin is None: return [], [review_rubric.finding("E_RUBRIC_FACTS_UNREADABLE", str(PLAN_PATH), "计划缺 prd/arch pin：算不出 ARCH 遗漏候选，不得凭模型编造")]
    prd_snap, pf = operation.verified_snapshot(("prd", *prd_pin), {"role": "registered"})
    arch_snap, af = operation.verified_snapshot(("arch", *arch_pin), {"role": "registered"})
    if prd_snap is None or arch_snap is None or pf or af: return [], [review_rubric.finding("E_RUBRIC_FACTS_UNREADABLE", "arch/", f"已注册 PRD {prd_pin[0]} rev{prd_pin[1]} 或 ARCH {arch_pin[0]} rev{arch_pin[1]} 读不到：候选集无法计算")]
    drawings, drawing_problems = latest_drawings(operation)
    return ([], drawing_problems) if drawing_problems else (doc_facts.arch_omission_candidates(prd_snap.block or {}, arch_snap.block or {}, drawings), [])

_arch_history = cache(lambda: _read_json(Path(__file__).resolve().parents[2] / "tests/fixtures/arch-history-45.json"))
arch_omission_candidates = doc_facts.arch_omission_candidates

def check_arch_review(root: str | Path, report: Any, *, report_source: tuple[str, str] | None = None) -> dict[str, Any]:
    """ARCH 评审的 service 入口：候选集机器先算，双线/判级/fundamental 在 rubric。"""
    if report_source is not None and (replay := review_rubric.replay_arch_history(report, report_source, _arch_history())) is not None: return replay
    candidates, problems = arch_candidates(root)
    result = review_rubric.arch_review(report, candidates)
    result["payload"]["machine_candidates"] = candidates
    return _merge_problems(result, problems)

def milestone_to_state(plan: Mapping[str, Any], prd: Any, drawings: Iterable[Any], milestone: str | None = None, deferred: Any = None) -> dict[str, Any]:
    """``to_state`` 可证性（判定在 :mod:`codist.doc_facts`，纯只读）。"""
    return doc_facts.milestone_to_state(plan, prd, list(drawings or ()), milestone, deferred)

def milestone_to_state_from_root(root: str | Path, milestone: str | None = None) -> dict[str, Any]:
    """从注册事实（计划 + 已注册 PRD 快照 + 已注册图纸快照）算 to_state 可证性。"""
    operation = open_operation(root)
    plan = plan_state(operation)
    if plan.get("error") or plan["data"] is None: return doc_facts.unprovable([_facts_problem(str(PLAN_PATH), "计划读不了：to_state 无从证明")], milestone)
    data = plan["data"]
    if not isinstance(data.get("requirement_milestone"), Mapping): return doc_facts.unprovable([_facts_problem(str(PLAN_PATH), "计划缺 requirement_milestone 对象：覆盖评估算不出")], milestone)
    pin = doc_facts.plan_pin(data, "prd")
    snap, sf = operation.verified_snapshot(("prd", *pin), {"role": "registered"}) if pin is not None else (None, [])
    drawings, problems = latest_drawings(operation)
    if snap is None or sf:
        problems.insert(0, _facts_problem("prd/", "已注册 PRD 读不到：里程碑 to_state 无从证明"))
    if problems: return doc_facts.unprovable(problems, milestone)
    norm_d = [{**d, "scope": drawing_registry._scope_from_tasks(d.get("tasks") or ())} if "scope" not in d else d for d in drawings]
    return doc_facts.milestone_to_state(data, snap.block, norm_d, milestone)

# ---- R33：前驱归并与节点验证编排（唯一取数权在 operation） ----

def merge_prior_chain(direct_claim: Mapping[str, Any] | None, prior_chain: Any, *, previous_revisions: Sequence[int], discovered=None) -> tuple[dict[int, dict[str, Any]] | None, list[dict[str, str]]]:
    """输入归一化层的唯一 ``prior_chain`` 入口：先验整表键与节点身份，再合并单侧字段。"""
    def invalid(message: str) -> list[dict[str, str]]:
        return [_finding("E_REVIEW_RECORD_STALE", "/input/prior", message)]

    claims: dict[int, dict[str, Any]] = {}
    prior_chain = discovered if prior_chain is None else prior_chain
    if prior_chain is not None and not isinstance(prior_chain, Mapping):
        return None, invalid("prior_chain 必须是对象")
    if prior_chain is not None:
        for key in prior_chain:
            if not is_int(key) or key < 1:
                return None, invalid(f"prior_chain 键必须是 ≥1 的整数（布尔不算），实际 {key!r}")
            if key not in previous_revisions:
                return None, invalid(f"prior_chain[{key}] 不在候选的已注册前版中")
    for key, value in (prior_chain or {}).items():
        if not isinstance(value, Mapping) or value.get("report") is None:
            return None, invalid(f"prior_chain[{key}] 必须是含 report 的节点声明")
        claims[key] = dict(value)
    if not isinstance(direct_claim, Mapping):
        return claims, []
    revision = direct_claim.get("rev")
    if not is_int(revision) or revision < 1: return None, invalid(f"前报声明版本非法：{revision!r}")
    if revision in claims:
        merged, conflicts = review_inputs.merge_direct_claim(direct_claim, claims[revision])
        if conflicts: return None, invalid(f"同版前驱双源绑定冲突（{', '.join(conflicts)}）：先归并再验证，矛盾不得复用节点")
        claims[revision] = merged
    else:
        claims[revision] = dict(direct_claim)
    return claims, []

def _remember_node(node_cache: dict[int, Any], revision: int, node: Any, findings: Sequence[Mapping[str, str]], status: str = "rejected") -> None:
    """节点缓存只有一个写者：成功、缺件与错误结果都显式记录状态。"""
    node_cache[revision] = (node, [dict(item) for item in findings], status)

def _verified_pin_map(operation, raw_pins: Any, required_pins: Sequence[Mapping[str, Any]] | None, findings: list[dict[str, str]], path: str) -> dict[tuple[str, str], dict[str, Any]] | None:
    if not isinstance(raw_pins, list): findings.append(_finding("E_REVIEW_RECORD_STALE", path, "pins 必须是数组")); return None
    before, by_key = len(findings), {}
    for pin in raw_pins:
        if (prob := explicit_pin_problem(pin)) is not None: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"pin 形状非法: {prob}")); continue
        if (key := (pin["kind"], pin["id"])) in by_key: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"重复 pin: {key}")); continue
        snap, sf = operation.verified_snapshot((pin["kind"], pin["id"], pin["rev"]), {"role": "registered", "pin_hash": pin["hash"]})
        if snap is None or sf: findings.append(_finding("E_REVIEW_RECORD_STALE", path, sf[0]["message"] if sf else f"pin {pin['id']} rev{pin['rev']} 不可核"))
        else: by_key[key] = dict(pin)
    if required_pins is not None:
        req_keys: set[tuple[str, str]] = set()
        for rpin in required_pins:
            if (prob := explicit_pin_problem(rpin)) is not None: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"必需 pin 形状非法: {prob}")); continue
            req_keys.add(rkey := (rpin["kind"], rpin["id"])); (findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"缺少或不匹配必需 pin {rpin['id']} rev{rpin['rev']}")) if by_key.get(rkey) != dict(rpin) else None)
        if set(by_key) != req_keys: findings.append(_finding("E_REVIEW_RECORD_STALE", path, "pins 含未声明的多余上游条目"))
    return by_key if len(findings) == before else None

def _scope_and_pins(operation, kind: str, block: Mapping[str, Any], prev_block: Mapping[str, Any] | None, findings: list[dict[str, str]], *, declared_pins: Any = None, prd_block: Mapping[str, Any] | None = None) -> tuple[dict[str, list[str]], list[dict[str, Any]]]:
    cross_pins, cross_ok = None, True
    if kind == "drawing":
        targets, cross_ok = slice_digest.drawing_cross_refs(block)
        if cross_ok: cross_pins = resolve_cross_drawing_pins(operation, targets, declared_pins, findings)
    if kind == "arch" and prd_block is None:
        pinned = block.get("prd")
        if isinstance(pinned, Mapping) and is_int(pinned.get("rev")):
            snap, sf = operation.verified_snapshot(("prd", pinned.get("id"), pinned.get("rev")), {"role": "registered", "pin_hash": pinned.get("hash")})
            prd_block = snap.block if (snap is not None and not sf) else None
    return doc_facts.doc_scope(kind, block, prev_block, cross_pins, cross_ok, prd_block, findings)

def _historical_cross_pins_for(operation, aid: str, revision: int, block: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    targets, cross_ok = slice_digest.drawing_cross_refs(block)
    if not cross_ok:
        return None
    registered = {("drawing", did): hashes for did, _ in targets if (hashes := operation.drawing_hashes(did))}
    return doc_facts.historical_cross_pins(operation.events(), registered, aid, revision, targets)

def _verify_prior_identity(operation, kind: str, p_art: Mapping[str, Any], p_rev: int, prior_block: Mapping[str, Any] | None, findings: list[dict[str, str]]) -> None:
    if prior_block is None: return
    if kind in review_model._DECLARED_ID:
        if (kind == "drawing" and prior_block.get("schema") == drawing_registry.ARTIFACT_SCHEMA) or prior_block.get(review_model._DECLARED_ID[kind]) != p_art["id"] or prior_block.get("revision") != p_rev: _stale(findings, "/input/prior/artifact", "前版为图纸投影或机器块内 ID/revision 与前报声明版本不一致"); return
        snap, sf = operation.verified_snapshot((kind, p_art["id"], p_rev), {"role": "registered"})
        if snap is None or sf or not snap.content_hash: _stale(findings, "/input/prior/artifact", f"无法核对已注册前版内容哈希: {sf[0]['message'] if sf else 'unreadable'}"); return
        if review_model._draft_hash(operation.root, kind, str(p_art.get("path") or ""), block=prior_block) != snap.content_hash: _stale(findings, "/input/prior/artifact", "前版内容哈希与已注册版本不符：未注册工作稿不得作为继承来源")
    elif kind == "milestones":
        if p_art.get("id") != review_model.MILESTONES_ID or prior_block.get("schema") != doc_facts.MILESTONES_SCHEMA: _stale(findings, "/input/prior/artifact", f"前版里程碑候选身份或草案 schema 非法: {p_art.get('id')!r}"); return
        if _check_milestones_shape(prior_block, findings): doc_snapshot.verify_milestone_confirmed(operation, p_rev, doc_facts.plan_projection(dict(prior_block)), findings)

def read_prior_bytes(reader: Callable[[str], bytes], sealed: SealedBytes) -> tuple[str, bytes | None, list[dict[str, str]]]:
    """唯一 ``.raw`` 读取出口：凭据已核过元数据，返回三态 (ok|missing|error, bytes|None, findings)。"""
    if not isinstance(sealed, SealedBytes):
        raise TypeError("原文读取必须持有同一操作的签发凭据")
    try:
        raw = reader(sealed.path)
    except (FileNotFoundError, KeyError):
        return "missing", None, []
    except Exception as exc:
        return "error", None, [_finding("E_REVIEW_RECORD_STALE", "/input/prior/artifact", f"前报快照读取失败（{type(exc).__name__}: {exc}）：I/O 故障不得降级为 missing_snapshot")]
    if not isinstance(raw, (bytes, bytearray)):
        return "error", None, [_finding("E_REVIEW_RECORD_STALE", "/input/prior/artifact", "前报快照字节与声明哈希或长度不符")]
    frozen = raw if type(raw) is bytes else bytes(raw)
    if len(frozen) != sealed.bytes_len or sha256_hex(frozen) != sealed.sha256:
        return "error", None, [_finding("E_REVIEW_RECORD_STALE", "/input/prior/artifact", "前报快照字节与声明哈希或长度不符")]
    return "ok", frozen, []

def build_window_span(lines, roffs, text, ln, eln, vis=None, *, clens=None):
    """Build displayed span plus per-char raw intervals and O(1) truncation-gap prefix sums."""
    if not (1 <= ln <= eln <= len(lines)): return None
    vkind, ranges, seps = (vis.get("kind") if isinstance(vis, Mapping) else None), [], []
    if vis is None:
        for i in range(ln, eln + 1):
            ls, le = roffs[i - 1], roffs[i]; ld = ls + len(lines[i - 1]); ranges.append((ls, ld))
            if i < eln: seps.append((ld, le))
    elif vkind == "shard":
        cs, ce = vis.get("start_char"), vis.get("end_char")
        if not (is_int(cs) and is_int(ce) and 0 <= cs <= ce <= len(text)): return None
        for i in range(ln, eln + 1):
            ls, le = roffs[i - 1], roffs[i]
            if le <= cs or ls >= ce: return None
            ld = ls + len(lines[i - 1]); vs = min(max(cs, ls), ld); ranges.append((vs, max(vs, min(ce, ld))))
            if i < eln: sep_s = max(cs, ld); seps.append((sep_s, max(sep_s, min(ce, le))))
    elif vkind == "upstream" and isinstance(shown := vis.get("lines"), Mapping):
        for i in range(ln, eln + 1):
            if not isinstance(stxt := shown.get(i), str): return None
            ls, le = roffs[i - 1], roffs[i]; ld = ls + (clens[i - 1] if clens is not None else len(lines[i - 1])); ve = ls + len(stxt)
            if ve > ld or text[ls:ve] != stxt: return None
            ranges.append((ls, ve))
            if i < eln: seps.append((ld, le))
    else: return None
    parts, st, en = [], [], []
    for oidx, (vs, ve) in enumerate(ranges):
        parts.append(text[vs:ve]); st.extend(range(vs, ve)); en.extend(range(vs + 1, ve + 1))
        if oidx < len(seps): st.append(seps[oidx][0]); en.append(seps[oidx][1])
    span = "\n".join(parts); n = len(span); gpre, zpre = [0] * (n + 1), [0] * (n + 1)
    for k in range(n):
        gpre[k + 1] = gpre[k] + (1 if (k + 1 < n and en[k] != st[k + 1]) else 0)
        zpre[k + 1] = zpre[k] + (1 if st[k] == en[k] else 0)
    return ranges, span, st, en, gpre, zpre

def _attribute_for_vis(tinfo: Any, ln: int, eln: int, quote: str, vis_one: Mapping[str, Any] | None) -> tuple[Any, bool, int, int, int] | None:
    lines, mr, js, rj, (roffs, j_off, je, text), _, ok, (_, excl), aux = tinfo
    if not quote or mr is None or not ok or not rj or (built := build_window_span(lines, roffs, text, ln, eln, vis_one, clens=aux["clens"])) is None: return None
    _, span, st, en, gpre, zpre = built; j_end, obj_list, obj_ends, ql = (roffs[je] if je >= js else j_off), aux["obj_list"], aux["obj_ends"], len(quote); uid, cites_pin, pos, cnt, lo, hi = None, False, 0, 0, len(text), -1
    while (p := span.find(quote, pos)) != -1:
        pos, cnt = p + 1, cnt + 1
        if (gpre[p + ql - 1] - gpre[p]) > 0 or (zpre[p + ql] - zpre[p]) > 0 or (rs := st[p]) < j_off or (re_ := en[p + ql - 1]) > j_end: return None
        hs, he = rs - j_off, re_ - j_off; idx = bisect_right(obj_ends, hs)
        if idx >= len(obj_list) or not (obj_list[idx][0] <= hs and he <= obj_list[idx][1]): return None
        oid = obj_list[idx][2]
        if uid is not None and uid != oid: return None
        uid, lo, hi = oid, min(lo, rs), max(hi, re_)
        if (ex := excl.get(oid)) is not None and hs < ex[1] and ex[0] < he: cites_pin = True
    return (uid, cites_pin, lo, hi, cnt) if (cnt and uid is not None) else None

def _norm_evidence(operation, pair: tuple[str, str], ev: Mapping[str, Any] | None, art_path: str, art_tinfo: Any, pin_map: Mapping[tuple[str, str], Mapping[str, Any]] | None, _store: Any = None, *, vis: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    if not isinstance(ev, Mapping) or not isinstance(mat := ev.get("material"), str) or not isinstance(quote := ev.get("quote"), str) or not quote.strip(): return None
    ln, eln = ev.get("line"), ev.get("end_line", ev.get("line"))
    if not (is_int(ln) and is_int(eln)): return None
    if mat == art_path: tgt, tinfo = ("self",), art_tinfo
    else:
        if not (isinstance(vis, Mapping) and isinstance(snap := vis.get("snap"), VerifiedSnapshot)): return None
        pin = (pin_map or {}).get((snap.kind, snap.artifact_id))
        if not isinstance(pin, Mapping) or pin.get("rev") != snap.rev or snap.path != mat or snap.content_hash != pin.get("hash"): return None
        chk, cf = operation.verified_snapshot((snap.kind, snap.artifact_id, snap.rev), {"role": "registered", "path": mat, "pin_hash": pin["hash"], "raw_sha256": snap.raw_sha256})
        if chk is None or cf: return {"stale": True}
        if (tinfo := snap.tinfo) is None: return None
        tgt = ("up", snap.kind, snap.artifact_id)
    vis_list = [{"kind": "shard", "start_char": a, "end_char": b} for a, b in wins] if (isinstance(vis, Mapping) and vis.get("kind") == "shard" and isinstance(wins := vis.get("windows"), tuple) and wins) else [vis]
    results = [_attribute_for_vis(tinfo, ln, eln, quote, v1) for v1 in vis_list]
    return {"pair": pair, "target": tgt, "oid": results[0][0], "cites_pin": results[0][1]} if (results[0] is not None and all(r == results[0] for r in results[1:])) else None

def _node_upstream(operation, pin_map: Mapping[tuple[str, str], Mapping[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    upstream = {}
    for key, pin in pin_map.items():
        snap, sf = operation.verified_snapshot((pin["kind"], pin["id"], pin["rev"]), {"role": "registered", "pin_hash": pin["hash"]})
        if snap is not None and not sf: upstream[key] = {"rev": snap.rev, "hash": snap.content_hash, "block": snap.block, "tinfo": snap.tinfo}
    return upstream

def _node_view(revision: int, node: Mapping[str, Any]) -> dict[str, Any]:
    return {"rev": revision, "block": node.get("block") or {}, "pin_map": node.get("pin_map") or {}, "digests": node.get("item_digests") or {}, "tinfo": node.get("tinfo"), "upstream": node.get("upstream") or {}}

def prepare_hop_nodes(operation, kind: str, aid: str, start_rev: int, current_rev: int, prev_revs: Sequence[int], source_node: Mapping[str, Any], current_node: Mapping[str, Any], chain: Mapping[int, Mapping[str, Any]], state: dict[str, Any], replay: Callable[..., Any], out_findings: list[dict[str, str]] | None = None) -> tuple[list[dict[str, Any]] | None, str]:
    nodes, saw_unverified = [_node_view(start_rev, source_node)], False
    for revision in (r for r in prev_revs if start_rev < r < current_rev):
        cached, findings = _load_mid_node(operation, kind, aid, revision, prev_revs, chain, state, replay)
        if cached is not None: nodes.append(_node_view(revision, cached))
        elif findings: (out_findings.extend(f for f in findings if f not in out_findings) if out_findings is not None else None); return None, "stale"
        else: saw_unverified = True
    return (None, "unverifiable") if saw_unverified else ([*nodes, _node_view(current_rev, current_node)], "ok")

def _prev_revision(prev_revs: Sequence[int], rev: Any) -> int | None:
    """从已注册版本集合取小于目标版本的最大前版；生产端、签发前取证与读后重放共用。"""
    return max((r for r in prev_revs if is_int(r) and is_int(rev) and r < rev), default=None)

def _load_mid_node(operation, kind: str, aid: str, revision: int, prev_revs: Sequence[int], chain: Mapping[int, Mapping[str, Any]], state: dict[str, Any], replay: Callable[..., Any]) -> tuple[Any, list[dict[str, str]]]:
    node_cache, mid_cache = state["node_cache"], state["mid_cache"]
    if revision in node_cache: return node_cache[revision][:2]
    if revision in mid_cache: return mid_cache[revision]
    if isinstance(chain.get(revision), Mapping):
        node, findings, status = verify_node({**chain[revision], "rev": revision, "kind": kind, "artifact_id": aid, "prev_revs": list(prev_revs), "state": state}, operation, replay)
        _remember_node(node_cache, revision, node, findings, status)
        return node_cache[revision][:2]
    msnap, mp = operation.verified_snapshot((kind, aid, revision), {"role": "doc", "require_digest": True})
    block, declared = (msnap.block if msnap is not None else None), None
    if block is not None and not mp and kind == "drawing":
        declared = _historical_cross_pins_for(operation, aid, revision, block)
        if declared is None: _stale(mp, "/input/prior/pins", "中间图纸跨图依赖历史版本不可核")
    pin_map = None
    if block is not None and not mp:
        prev_r = _prev_revision(prev_revs, revision)
        previous = _snap_block(operation, kind, aid, prev_r, role="doc") if (kind == "arch" and prev_r is not None) else None
        _, pins = _scope_and_pins(operation, kind, block, previous, mp, declared_pins=declared)
        pin_map = _verified_pin_map(operation, pins, pins, mp, "/input/prior/pins") if not mp else None
    digests = _cached_item_digests(state["dig_cache"], revision, kind, block) if (block is not None and pin_map is not None and not mp) else None
    node = {"rev": revision, "block": block, "pin_map": pin_map, "item_digests": digests, "tinfo": msnap.tinfo if msnap is not None else None, "upstream": _node_upstream(operation, pin_map or {})} if digests is not None else None
    mid_cache[revision] = (node, [dict(item) for item in mp])
    return mid_cache[revision]

# P0–P3 三道门（AC-156 / REQ-131）：注册 / 派工 / 收口一处判定

#: 门判定结果的 schema（只读投影，不落盘）。
GATES_SCHEMA = "codist/review-gates@1"
#: 报告里的“已修”状态写法统一折成 ``closed``；``review_debt.cleared`` 是唯一判据。

def _gate_finding(code: str, path: str, message: str) -> dict[str, str]:
    """门判定只返回既有码表里的码（``review_debt.GATE_CODES``）。"""
    if code not in review_debt.GATE_CODES:
        raise ValueError(f"review_checks#gates 不许返回未登记的码：{code}")
    return {"code": code, "severity": "block", "path": path, "message": message}

def _entry_view(item: Any) -> dict[str, Any] | None:
    """把报告 finding / 债务行归一成 ``{severity,status,code,path,message,...}``。"""
    if not isinstance(item, Mapping):
        return None
    try:
        severity = review_debt.severity_of(item.get("severity"))
    except ValueError:
        return None
    status = item.get("status")
    status = "closed" if isinstance(status, str) and status in review_rubric.FIXED_FINDING_STATUSES else (status if isinstance(status, str) else "open")
    view: dict[str, Any] = {
        "severity": severity, "status": status, "code": str(item.get("code") or ""),
        "path": str(item.get("path") or ""), "message": str(item.get("message") or item.get("summary") or ""),
        "id": str(item.get("id") or ""), "owner": str(item.get("owner") or ""),
        "due": str(item.get("due") or ""), "artifact": str(item.get("artifact") or ""),
    }
    if isinstance(waiver := item.get("waiver"), Mapping):
        view["waiver"] = dict(waiver)
    return view

def _blocking(entries: Iterable[Mapping[str, Any]], gate: str, *, now: str | None = None) -> list[dict[str, Any]]:
    return [dict(e) for e in entries if not review_debt.cleared(e, now=now) and review_debt.gate_effects(str(e["severity"]))[gate]]

def _gate_result(name: str) -> dict[str, Any]:
    return {"gate": name, "verdict": "pass", "findings": [], "blocking": [], "debt": []}

def _expected_doc_brief(report: Mapping[str, Any], artifact: Mapping[str, Any], covered: Any, total: Any, shard_count: Any, ind_note: str) -> str:
    return f"doc_review type={artifact.get('kind')} mode={report.get('mode')} stage={report.get('stage')} {artifact.get('id')} rev{artifact.get('rev')} covered={covered}/{total} shards={shard_count} conclusion={report.get('conclusion')} {ind_note}"[:review_schema.MAX_BRIEF_CHARS]

def _check_derived_receipt(report: Mapping[str, Any], receipt: Mapping[str, Any], artifact: Mapping[str, Any], covered: int, total: int, shard_count: int, inherited_count: int, require_execution: bool, findings: list[dict[str, str]]) -> None:
    """读后按已验通道证明与重建证据行复算并精确核对 brief / independence / summary.inherited_count。"""
    summary = receipt.get("summary")
    if not isinstance(summary, Mapping) or summary.get("inherited_count") != inherited_count:
        _stale(findings, "/input/doc_receipt/summary/inherited_count", f"收据 summary.inherited_count 与权威 scope 实际继承行数 {inherited_count} 不一致")
    ind = receipt.get("independence")
    exp_decl = report.get("conclusion") in review_schema.PASSING_CONCLUSIONS
    reviewers = ind.get("reviewers") if isinstance(ind, Mapping) else None
    if not isinstance(ind, Mapping) or ind.get("declared") is not exp_decl:
        _stale(findings, "/input/doc_receipt/independence/declared", "收据 independence.declared 与结论或通道证明不一致")
    proof0 = reviewers[0] if (isinstance(reviewers, list) and reviewers and isinstance(reviewers[0], Mapping)) else None
    ok_note = review_schema.independence_from_proof(proof0, {"provider": f"!{proof0['provider']}", "model": f"!{proof0['model']}"}) if (proof0 and isinstance(proof0.get("provider"), str) and isinstance(proof0.get("model"), str)) else (False, "")
    exp_note = ok_note[1] if ok_note[0] else None
    if require_execution or (isinstance(ind, Mapping) and ind.get("declared") is True):
        if not isinstance(ind, Mapping) or exp_note is None or ind.get("note") != exp_note:
            _stale(findings, "/input/doc_receipt/independence/note", "收据 independence.note 与已验通道证明复算结果不一致")
        if isinstance(ind, Mapping) and isinstance(reviewers, list) and reviewers and canonical_bytes(ind.get("reviewer")) != canonical_bytes(reviewers[-1]):
            _stale(findings, "/input/doc_receipt/independence/reviewer", "收据 independence.reviewer 与末片通道证明不一致")
    brief_note = exp_note if exp_note is not None else (ind.get("note") if isinstance(ind, Mapping) and isinstance(ind.get("note"), str) else "")
    if report.get("brief") != _expected_doc_brief(report, artifact, covered, total, shard_count, brief_note):
        _stale(findings, "/brief", "主报告 brief 与重建覆盖数、分片数、结论或独立性说明不一致")

def _report_sha256(report: Any) -> str:
    try:
        return sha256_hex(canonical_bytes(dict(report))) if isinstance(report, Mapping) else ""
    except (TypeError, ValueError):
        return ""

def document_policy_findings(root, kind, now, *, events=None):
    ev = review_model._events(root) if events is None else list(events)
    if review_inputs.resolve_document_policy(ev, {"kind": kind}, now).required:
        return [_gate_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "本次注册须重放文档执行收据")]
    return []

def _check_doc_receipt_gate(root_path: Path, report: Any, artifact: Any, findings: list[dict[str, str]], *, doc_receipt_check: Any = None, file_reader: Any = None, trusted_exec_sha256: str | None = None, author_channel: Any = None, policy: Any = None, now: str | None = None, events: Any = None, proof_out: dict[str, Any] | None = None) -> None:
    """注册门消费文档收据复核结果：支持显式复核结果、内存读取器或盘上证据包，收据或 exec 不可读一律 fail-closed。"""
    rep_in = report.get("input") if isinstance(report, Mapping) else None
    ref = rep_in.get("doc_receipt") if isinstance(rep_in, Mapping) else None
    claimed_exec = ref.get("exec_sha256") if isinstance(ref, Mapping) else None
    ev = review_model._events(root_path) if events is None else list(events)
    resolved = review_inputs.resolve_document_policy(ev, artifact, now, trusted_exec_sha256, author_channel, claimed_exec=claimed_exec, policy=policy)
    if proof_out is not None:
        proof_out.update({"claimed_exec": claimed_exec, "doc_receipt": {"sha256": ref.get("sha256"), "bytes_len": ref.get("bytes_len"), "exec_sha256": claimed_exec, "exec_bytes_len": ref.get("exec_bytes_len")} if isinstance(ref, Mapping) else None, "policy": {"applies": resolved.applies, "required": resolved.required, "require_native": resolved.require_native, "need_exec": resolved.need_exec, "trusted_exec": resolved.trusted_exec, "author": [resolved.author.get("provider"), resolved.author.get("model")] if isinstance(resolved.author, Mapping) else None}})
    if not isinstance(ref, Mapping):
        if resolved.need_exec or doc_receipt_check is not None or file_reader is not None:
            findings.append(_gate_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "报告缺少合法文档评审执行收据 doc_receipt 绑定"))
        return
    if (ver := None if resolved.need_exec else doc_receipt_check) is None:
        reader = file_reader if callable(file_reader) else (lambda p: (root_path / p).read_bytes())
        rel = _claimed_path(artifact)
        try:
            art_raw = (root_path / rel).read_bytes() if rel else None
        except OSError:
            art_raw = None
        options = {}
        if resolved.required and resolved.trusted_exec and isinstance(art_raw, bytes):
            loader = review_inputs.prior_document_loader(root_path)
            options, ver = review_inputs.document_replay_options(root_path, artifact, art_raw, document_receipt_inputs, loader)
        if ver is None:
            ver = verify_document_receipt(report, artifact, artifact.get("scope") if isinstance(artifact.get("scope"), Mapping) else {}, file_reader=reader, raw=art_raw, require_execution=resolved.need_exec, root=root_path, trusted_exec_sha256=resolved.trusted_exec, author_channel=resolved.author, require_native=resolved.require_native, **options)
        if ver.get("ok") is True and not resolved.need_exec and (ex_res := doc_review.read_checked_json(reader, ref.get("exec_path"), ref.get("exec_sha256"), ref.get("exec_bytes_len"), doc_review.EXEC_SCHEMA, "exec"))[0] is None:
            findings.append(_gate_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", ex_res[2]))
            return
    if not isinstance(ver, Mapping) or ver.get("ok") is not True:
        items = ver.get("findings") if isinstance(ver, Mapping) else None
        mapped = [_gate_finding(str(it["code"]) if it.get("code") in review_debt.GATE_CODES else "E_REVIEW_RECORD_STALE", str(it.get("path") or "/input/doc_receipt"), str(it.get("message") or "文档收据复核未通过")) for it in (items if isinstance(items, Sequence) else ()) if isinstance(it, Mapping)]
        findings.extend(mapped or [_gate_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "文档收据复核未通过")])
        return
    rec = ver.get("receipt")
    rec_raw = (canonical_bytes(rec) + b"\n") if isinstance(rec, Mapping) else b""
    cur_rep_sha = _report_sha256(report)
    if sha256_hex(rec_raw) != ref.get("sha256") or len(rec_raw) != ref.get("bytes_len"):
        findings.append(_gate_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "收据复核结果与报告绑定的 doc_receipt 不匹配"))
    elif not doc_review.is_hex64(ver.get("report_sha256")) or not cur_rep_sha or ver.get("report_sha256") != cur_rep_sha:
        findings.append(_gate_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "复核结果与当前报告不一致"))
    elif doc_receipt_check is not None and not resolved.need_exec:
        ver_items = [it for it in ver["items"] if isinstance(it, Mapping)] if isinstance(ver.get("items"), list) else []
        cov_items = [it for it in ver_items if it.get("status") == "covered"]
        e_shards = rec.get("evidence_shards")
        if rej := check_evidence_shards(e_shards, ref, artifact, rec.get("summary")):
            findings.append(_gate_finding("E_REVIEW_RECORD_STALE", rej.path, rej.message))
        _check_derived_receipt(report, rec, artifact, len(cov_items), len(ver_items), len(e_shards) if isinstance(e_shards, list) else -1, sum(1 for it in cov_items if it.get("source") == "inherited"), False, findings)

def gates(root: str | Path, *, report: Any = None, report_source: tuple[str, str] | None = None, findings: Any = None, conclusion: str | None = None, artifact: Any = None, required_pins: Any = None, pin_only: bool = False, owner: str = "supervisor", due: str = "", now: str | None = None, doc_receipt_check: Any = None, file_reader: Any = None, trusted_exec_sha256: str | None = None, author_channel: Any = None, policy: Any = None, events: Any = None, proof_out: dict[str, Any] | None = None) -> dict[str, Any]:
    """唯一门判定：读同一张 P0–P3 表，产出注册 / 派工 / 收口三处结论（纯读）。"""
    root_path = Path(root)
    legacy = isinstance(report, Mapping) and report.get("schema") in review_schema.LEGACY_SCHEMAS
    entries = [v for k in ("findings", "issues") for item in (report.get(k) if isinstance(report.get(k), list) else ()) if (v := _entry_view(item)) is not None] if isinstance(report, Mapping) else []
    if isinstance(report, Mapping) and conclusion is None:
        conclusion = report["conclusion"] if isinstance(report.get("conclusion"), str) else None
    entries.extend(v for item in (findings if isinstance(findings, (list, tuple)) else ()) if (v := _entry_view(item)) is not None)
    debt_snapshot = review_debt._read_p2_checked(root_path)
    debt_document, debt_present, debt_problems = debt_snapshot
    debt_items = debt_document.get("items") if isinstance(debt_document, dict) else None
    table_entries = [v for row in (debt_items if isinstance(debt_items, list) else ()) if isinstance(row, dict) and (v := _entry_view(row)) is not None]
    count = sum(isinstance(row, dict) for row in debt_items) if isinstance(debt_items, list) else 0
    state = "absent" if not debt_present else "malformed" if not isinstance(debt_items, list) else "empty" if count == 0 else "items"
    table_state = {"state": state, "present": debt_present, "count": count if state in {"empty", "items"} else 0}
    table_problems = [_gate_finding("E_REVIEW_DEBT_SHAPE", "/items", f"{review_debt.P2_PATH.as_posix()} 存在但形状不成立：读不出来不能当成“没有债务”")] if state == "malformed" else debt_problems if debt_present else []
    combined = entries + table_entries
    # ---------------- 注册门 ----------------
    registration = _gate_result("registration")
    registration["findings"].extend(review_rubric.arch_guard_problems(report, None, None, artifact))
    pin_coverage = False
    if isinstance(report, Mapping) and isinstance(artifact, Mapping) and not legacy:
        registration["findings"].extend(_artifact_mismatch(report, artifact))
        pin_coverage = _check_claimed_binding(root_path, report, artifact, registration["findings"], required_pins=required_pins, pin_only=pin_only)
        _check_doc_receipt_gate(root_path, report, artifact, registration["findings"], doc_receipt_check=doc_receipt_check, file_reader=file_reader, trusted_exec_sha256=trusted_exec_sha256, author_channel=author_channel, policy=policy, now=now, events=events, proof_out=proof_out)
    if legacy:
        registration["findings"].append(_gate_finding("E_FIELD_OUT_OF_RANGE", "/schema", f"schema={report.get('schema')} 只读兼容：能读、能查，但不得作为注册依据；放行必须用 {review_schema.SCHEMA}（AC-163/c1）"))
    elif isinstance(report, Mapping) and not isinstance(artifact, Mapping):
        registration["findings"].append(_gate_finding("E_FIELD_MISSING", "/artifact", "注册门必须提供独立 artifact（含 path/sha256/bytes_len/scope）：没有独立事实就不能核对实际绑定"))
    elif report is None:
        registration["findings"].append(_gate_finding("E_FIELD_MISSING", "/report", "没有评审报告：缺项只能登记为债，不得注册"))
    elif conclusion is None:
        registration["findings"].append(_gate_finding("E_FIELD_MISSING", "/conclusion", "评审记录缺 conclusion：缺项只能登记为债，不得注册"))
    elif conclusion not in review_schema.PASSING_CONCLUSIONS:
        registration["findings"].append(_gate_finding("E_FIELD_OUT_OF_RANGE", "/conclusion", f"conclusion={conclusion!r} 不能注册：fail 只能登记为债"))
    elif isinstance(report, Mapping):
        for problem in review_schema.check_release_basis(report):
            if pin_coverage and isinstance(report.get("coverage"), dict) and (problem["code"], problem["path"]) == ("E_FIELD_MISSING", "/coverage"):
                continue
            registration["findings"].append(problem)
    blocking = _blocking(combined, "registration", now=now)
    if proof_out is not None:
        proof_out["waived_blocking"] = [dict(e) for e in combined if e.get("status") == "waived" and review_debt.gate_effects(str(e["severity"]))["registration"]]
    if blocking:
        registration["blocking"] = blocking
        registration["findings"].append(_gate_finding("E_MILESTONE_NOT_READY", "/findings", "有未清 P0/P1（" + "、".join(str(e.get("id") or e.get("path") or e.get("code") or "?") for e in blocking) + "）：注册门拒绝；P0/P1 未清不得注册，只能登记为债"))
    debt_art = str(artifact.get("label") or "") if isinstance(artifact, Mapping) else ""
    for entry in combined:
        if not review_debt.cleared(entry, now=now):
            try:
                registration["debt"].append(review_debt.debt_row_from_finding(dict(entry), owner=owner, due=due, artifact=debt_art))
            except ValueError:
                continue
    binding = binding_report(root_path, artifact, owner=owner, due=due or "2026-12-31", events=events)
    if isinstance(artifact, Mapping):
        if binding.get("degraded"):
            registration["debt"].extend(dict(row) for row in binding.get("debt") or [] if isinstance(row, Mapping))
        if binding.get("code"):
            registration["findings"].append(_gate_finding(str(binding.get("code") or "E_FIELD_MISSING"), "/binding", str(binding.get("message") or "计划绑定不成立")))
    if registration["findings"]:
        registration["verdict"] = "fail"
    elif registration["debt"] or conclusion == "pass-with-notes":
        registration["verdict"] = "pass-with-notes"
    else:
        registration["verdict"] = "pass"
    if registration["verdict"] == "pass-with-notes":
        unready = [row for row in registration["debt"] if not row["owner"].strip() or not review_debt.valid_due(row["due"])]
        if unready:
            registration["verdict"] = "fail"
            registration["findings"].append(_gate_finding("E_FIELD_MISSING", "/findings", f"pass-with-notes 的 P2 债必须带 owner 与到期：缺项的条目是 {[row['id'] for row in unready]}"))
    if table_problems:
        registration["findings"].extend(table_problems)
        registration["verdict"] = "fail"
    if pin_coverage and registration["verdict"] in review_schema.PASSING_CONCLUSIONS:
        registration["scope_note"] = "pin-only 评审：覆盖对象是 pin 差集，不是 REQ 差集"
    registration["table"] = table_state

    # ---------------- 派工门 ----------------
    dispatch = _gate_result("dispatch")
    if legacy:
        dispatch["findings"].append(_gate_finding("E_FIELD_OUT_OF_RANGE", "/schema", f"schema={report.get('schema')} 只读兼容：历史记录不得作为派工依据"))
    open_p0p1 = _blocking(combined, "dispatch", now=now)
    if open_p0p1:
        dispatch["blocking"] = open_p0p1
        dispatch["findings"].append(_gate_finding("E_MILESTONE_NOT_READY", "/findings", "有未清 P0/P1（" + "、".join(str(e.get("id") or e.get("path") or e.get("code") or "?") for e in open_p0p1) + "）：派工门拒绝；P2 才不挡派工"))
    dispatch["findings"].extend(table_problems)
    dispatch["verdict"] = "fail" if dispatch["findings"] else "pass"
    dispatch["table"] = table_state

    # ---------------- 收口门 ----------------
    closure = _gate_result("closure")
    closure["findings"].extend(table_problems)
    closure["findings"].extend(review_debt.closure_gate(root_path, now=now, snapshot=debt_snapshot))
    closure["findings"].extend(review_debt.legacy_debt_problems(root_path))
    closure["findings"].extend(review_store.split_decision_problems(root_path))
    closure["blocking"] = _blocking(table_entries, "closure", now=now)
    closure["verdict"] = "fail" if closure["findings"] else "pass"
    closure["table"] = table_state

    return {"schema": GATES_SCHEMA, "table": table_state, "gate_table": review_debt.gate_table(), "registration": registration, "dispatch": dispatch, "closure": closure, "binding": binding}

def _artifact_mismatch(report: Any, artifact: Mapping[str, Any]) -> list[dict[str, str]]:
    """报告绑定的制品必须就是本次注册/收口的制品（身份三项缺一即拒）。"""
    input_value = report.get("input") if isinstance(report, Mapping) else None
    declared = input_value.get("artifact") if isinstance(input_value, Mapping) else None
    if not isinstance(declared, Mapping):
        return [_gate_finding("E_FIELD_MISSING", "/input/artifact", "报告缺 input.artifact：注册门无法核对被签对象")]
    mismatch = [k for k in ("kind", "id", "rev") if k not in artifact or k not in declared or declared.get(k) != artifact.get(k)]
    if not mismatch:
        return []
    return [_gate_finding("E_REVIEW_RECORD_STALE", "/input/artifact", f"报告绑定的 {mismatch} 缺失或与本次对象不一致：拿别的版本/自说自话的报告注册不成立")]

def _claimed_path(artifact: Mapping[str, Any]) -> str:
    """独立 artifact 的路径：**只**认调用方给的 ``artifact.path``，不回退报告声明。"""
    if isinstance(value := artifact.get("path"), str) and value.strip():
        relative = value.replace("\\", "/")
        if not relative.startswith("/") and ":" not in relative and ".." not in relative.split("/"):
            return relative
    return ""

#: 注册门要求独立 artifact 必带的字段；缺任何一个都判不了“签的是哪份字节”。
ARTIFACT_REQUIRED = ("kind", "id", "rev", "path", "sha256", "bytes_len", "scope")

def _check_claimed_binding(
    root: Path, report: Mapping[str, Any], artifact: Mapping[str, Any],
    findings: list[dict[str, str]], *, required_pins: Any = None, pin_only: bool = False,
) -> bool:
    """注册门实际绑定：核对盘上字节、材料、上游 pin 与独立 scope，返回是否 pin-only 覆盖。"""
    input_value = report.get("input")
    if not isinstance(input_value, Mapping):
        findings.append(_gate_finding("E_FIELD_MISSING", "/input", "报告缺 input：注册门无法核对实际绑定"))
        return False
    missing = [key for key in ARTIFACT_REQUIRED if key not in artifact]
    if missing:
        findings.append(_gate_finding("E_FIELD_MISSING", "/artifact", f"独立 artifact 缺 {missing}：注册门要求 {list(ARTIFACT_REQUIRED)}，缺一项就判不了签的是哪份字节"))
        return False
    declared = input_value.get("artifact")
    if not isinstance(declared, Mapping):
        findings.append(_gate_finding("E_FIELD_MISSING", "/input/artifact", "报告缺 input.artifact：注册门无法核对实际绑定"))
        return False
    relative = _claimed_path(artifact)
    if not relative:
        findings.append(_gate_finding("E_FIELD_MISSING", "/input/artifact/path", "拿不到被签对象的仓库相对路径：字节哈希无从复核"))
    else:
        if artifact.get("kind") == "drawing" and declared.get("path") != relative:
            findings.append(_gate_finding("E_REVIEW_RECORD_STALE", "/input/artifact/path", "报告绑定的图纸路径与本次候选路径不一致"))
        try:
            data = (root / relative).read_bytes()
        except OSError as exc:
            findings.append(_gate_finding("E_FIELD_MISSING", "/input/artifact/path", f"读不到被签对象 {relative}（{exc}）：字节哈希不能由报告自证"))
        else:
            digest = sha256_hex(data)
            if declared.get("sha256") != digest:
                findings.append(_gate_finding("E_REVIEW_RECORD_STALE", "/input/artifact/sha256", f"报告绑定 sha256={declared.get('sha256')}，{relative} 当前是 {digest}：内容在评审后改过，结论作废"))
            if declared.get("bytes_len") != len(data):
                findings.append(_gate_finding("E_REVIEW_RECORD_STALE", "/input/artifact/bytes_len", f"报告绑定 bytes_len={declared.get('bytes_len')}，{relative} 当前是 {len(data)}"))
            for key in ("sha256", "bytes_len"):
                if key in artifact and artifact.get(key) != declared.get(key):
                    findings.append(_gate_finding("E_REVIEW_RECORD_STALE", f"/input/artifact/{key}", f"本次注册声明的 {key}={artifact.get(key)} 与报告的 {declared.get(key)} 不一致"))
    if input_value.get("rubric") != review_schema.RUBRIC:
        findings.append(_gate_finding("E_FIELD_OUT_OF_RANGE", "/input/rubric", f"rubric 版本必须是 {review_schema.RUBRIC}，实际 {input_value.get('rubric')!r}"))
    _check_materials(root, input_value.get("materials"), findings)
    scope_view, scope_problems = _scope_view(artifact.get("scope"))
    empty_scope = scope_view is not None and not scope_problems and not any(scope_view.values())
    pins_cover_scope = pin_only is True and empty_scope
    pins = input_value.get("pins")
    findings_before_pins = len(findings)
    _check_pins(root, pins, findings, require_events=required_pins is not None or pins_cover_scope, pin_only=pins_cover_scope, artifact=artifact)
    kind = declared.get("kind")
    identifier, revision = declared.get("id"), declared.get("rev")
    if required_pins is not None:
        if not isinstance(required_pins, list):
            findings.append(_gate_finding("E_FIELD_MISSING", "/input/pins", "required_pins 必须是数组（本次机器块声明的上游 pin 集合）"))
        else:
            seen_explicit: set[tuple[Any, Any, Any, Any]] = set()
            for pin in required_pins:
                if (problem := explicit_pin_problem(pin)) is not None:
                    findings.append(_gate_finding("E_TYPE_MISMATCH", "/input/pins", f"显式必需 pin 形状坏：{problem}；上游集合不可核，判不了即拒"))
                    continue
                seen_explicit.add((pin["kind"], pin["id"], pin["rev"], pin["hash"]))
                _required_pin_missing(pin, pins, findings)
            if kind == "drawing":
                blk = _block_for(root, "drawing", identifier, revision, relative)
                for xpin in _extra_drawing_pins(root, blk, pins, findings, aid=identifier, rev=revision, path_hint=relative):
                    key = (xpin["kind"], xpin["id"], xpin["rev"], xpin["hash"])
                    if any(k[:2] == key[:2] and k != key for k in seen_explicit):
                        findings.append(_gate_finding("E_FIELD_MISSING", "/input/pins", f"显式必需 pin 与图纸跨图依赖 {xpin['id']} rev{xpin['rev']} 冲突：上游集合不可核"))
                    elif key not in seen_explicit:
                        _required_pin_missing(xpin, pins, findings)
    elif kind != "prd":
        for pin in _required_pins(root, {"kind": str(kind), "id": str(identifier), "rev": int(revision or 0), "path": relative}, findings, pins=pins):
            _required_pin_missing(pin, pins, findings)
    if scope_problems:
        findings.extend(scope_problems)
        return False
    if pins_cover_scope:
        return len(findings) == findings_before_pins
    if scope_view is None or empty_scope:
        findings.append(_gate_finding("E_FIELD_MISSING", "/artifact/scope", "注册门需要**独立于报告**的 scope（anchors/req_refs/ac_refs/tasks）：不拿报告的 coverage 自证覆盖；空范围不算覆盖"))
        return False
    _check_coverage(scope_view, _coverage_view(report.get("coverage")), findings)
    return False

def binding_report(root: str | Path, artifact: Any, *, owner: str = "supervisor", due: str = "2026-12-31", events: Any = None) -> dict[str, Any]:
    """读里程碑制品绑定降级面；尚未确认的前置态跳过，已注册版本原样复核。"""
    if not isinstance(artifact, Mapping): return {"degraded": [], "debt": []}
    if artifact.get("kind") != "milestones": return {"ok": True, "code": "", "message": "", "input": None, "degraded": [], "debt": []}
    if not isinstance(revision := artifact.get("rev"), int): return {"degraded": [], "debt": []}
    if not _has_plan_confirmation(root, revision, events=events): return {"ok": True, "code": "", "message": "", "input": None, "degraded": [], "debt": []}
    return review_store.binding(root, "milestones", str(artifact.get("id") or "PLAN"), revision, owner=owner, due=due, events=events)
def _has_plan_confirmation(root: str | Path, revision: int, *, events: Any = None) -> bool:
    """账本里是否已有该 ``rev`` 的 ``milestones.confirmed``；读不了按有处理（fail-closed）。"""
    try: evs = Ledger(Path(root)).verified_events() if events is None else events
    except (OSError, RuntimeError, ValueError, TypeError): return True
    return any(event.get("type") == "milestones.confirmed" and isinstance(event.get("object"), Mapping) and event["object"].get("rev") == revision for event in evs)


def _load_binding(report, reader, host, materials, *, expected_pins=None, expected_materials=None):
    ref = (report.get("input") or {}).get("doc_receipt")
    base = "/input/doc_receipt" if host.history_mode is None else "/input/prior/exec"
    if not isinstance(ref, Mapping):
        return Rejected(base, "主报告缺收据与执行事实绑定")
    rec, rec_raw, error = doc_review.read_checked_json(reader, ref.get("path"), ref.get("sha256"), ref.get("bytes_len"), doc_review.RECEIPT_SCHEMA, "receipts")
    if rec is None:
        return Rejected(base, error)
    ex, ex_raw, error = doc_review.read_checked_json(reader, ref.get("exec_path"), ref.get("exec_sha256"), ref.get("exec_bytes_len"), doc_review.EXEC_SCHEMA, "exec")
    if ex is None:
        return Rejected(f"{base}/exec" if host.history_mode is None else base, error)
    return seal_prior_bytes(report=report, receipt=CheckedJSON(ref["path"], rec_raw), execution=CheckedJSON(ref["exec_path"], ex_raw), host=host, materials=materials, expected_pins=expected_pins, expected_materials=expected_materials)


def _replay_upstream_lines(report: Mapping[str, Any], receipt: Mapping[str, Any], expected_artifact: Mapping[str, Any], expected_scope: Mapping[str, Any], raw: bytes | None, upstream_excerpts: Mapping[str, Sequence[tuple[int, str]]] | None, expected_pins: Sequence[Mapping[str, Any]] | None, expected_materials: Mapping[str, str] | None, findings: list[dict[str, str]], *, operation: Any = None) -> None:
    """非执行摘录重建的材料校验：有会话复用权威派生，无会话核显式摘录与绑定，不从收据兜底取 pins。"""
    up_decl, rep_in = receipt.get("upstream_lines"), (report.get("input") if isinstance(report.get("input"), Mapping) else {})
    mats, art_p, art_s = rep_in.get("materials"), str(expected_artifact.get("path", "")), expected_artifact.get("sha256")
    if not isinstance(mats, Mapping) or mats.get(art_p) != art_s: _stale(findings, "/input/materials", "主报告 input.materials 缺失或与候选快照哈希不匹配")
    if expected_materials is not None and mats != expected_materials: _stale(findings, "/input/materials", "主报告 materials 与调用方材料映射不一致")
    if expected_pins is not None and (receipt.get("pins") != list(expected_pins) or rep_in.get("pins") != list(expected_pins)): _stale(findings, "/input/pins", "收据或主报告 pins 与权威 pins 不一致")
    if operation is not None and raw is not None:
        kind, aid = str(expected_artifact.get("kind", "")), str(expected_artifact.get("id", ""))
        cur_block = doc_snapshot.receipt_machine(kind, art_p, raw)
        if cur_block is not None and kind == "milestones" and not _check_milestones_shape(cur_block, []): cur_block = None
        prev_b = None
        if kind == "arch" and is_int(expected_artifact.get("rev")):
            try:
                prev_r = _prev_revision(operation.registered_revisions(kind, aid), expected_artifact["rev"])
            except review_store.StoreError as exc:
                _stale(findings, exc.path, exc.detail)
                return
            prev_b = _snap_block(operation, kind, aid, prev_r, role="doc") if prev_r is not None else None
        ev = _binding_materials(operation, kind, cur_block, rep_in.get("pins"), expected_scope=expected_scope, prev_block=prev_b)
        if ev.pins is None and ev.error:
            _stale(findings, ev.error_path, ev.error)
            return
        if cur_block is None or ev.pins is None or receipt.get("pins") != list(ev.pins) or rep_in.get("pins") != list(ev.pins): _stale(findings, "/input/pins", "收据或主报告 pins 与候选权威 pins 不一致")
        full_mats = {art_p: art_s, **{p: s.raw_sha256 for p, s in ev.snapshots.items()}}
        if ev.error or ev.upstream_excerpts is None or not isinstance(mats, Mapping) or dict(mats) != full_mats:
            _stale(findings, "/input/doc_receipt/upstream_lines", "收据上游材料映射或展示行号与权威重算不一致")
        elif rej := check_upstream_lines(up_decl, set(ev.upstream_excerpts), ev.upstream_excerpts):
            _stale(findings, rej.path, rej.message)
        return
    if upstream_excerpts is not None:
        exp_paths = {m for m in upstream_excerpts if isinstance(m, str)}
        if rej := check_upstream_lines(up_decl, exp_paths, upstream_excerpts):
            _stale(findings, rej.path, rej.message)
        if isinstance(mats, Mapping) and any(not doc_review.is_hex64(mats.get(m)) for m in exp_paths): _stale(findings, "/input/materials", "主报告 materials 缺少已展示上游材料摘要")
    elif (isinstance(up_decl, Mapping) and up_decl) or (up_decl is not None and not isinstance(up_decl, Mapping)):
        _stale(findings, "/input/doc_receipt/upstream_lines", "收据声明了上游展示行但重放缺少会话或 upstream_excerpts")

def _binding_materials(operation, kind, block, historical_pins=None, *, expected_scope=None, prev_block=None, raw_sha256=None):
    """取证所需的整件快照与权威展示行，一次派生供签发与重放共用；缺失时把原因交给签发器。"""
    if block is None:
        return MaterialEvidence(None, {})
    problems: list[dict[str, str]] = []
    try:
        derived_scope, pins = _scope_and_pins(operation, kind, block, prev_block, problems, declared_pins=historical_pins)
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        return MaterialEvidence(None, {}, f"候选机器块无法确证 pins: {exc}")
    if problems:
        return MaterialEvidence(None, {}, problems[0]["message"], problems[0]["path"])
    snapshots = {}
    if operation is not None:
        for pin in pins:
            if explicit_pin_problem(pin):
                continue
            snap, errors = operation.verified_snapshot((pin["kind"], pin["id"], pin["rev"]), {"role": "registered", "pin_hash": pin["hash"]})
            problems.extend(errors)
            if snap is not None:
                snapshots[snap.path] = snap
    active_scope = expected_scope if isinstance(expected_scope, Mapping) else derived_scope
    up_ex = doc_materials.expected_upstream_excerpts(pins, active_scope, block, snapshots) if (not problems and len(snapshots) == len(pins)) else None
    return MaterialEvidence(pins, snapshots, problems[0]["message"] if problems else "", upstream_excerpts=up_ex, block=block, scope=active_scope, raw_sha256=raw_sha256)

def _history_materials(operation, kind, aid, rev, artifact, raw, *, prev_rev=None, prev_block=None):
    problems, hist_scope, source_sha = [], None, None
    block = doc_snapshot.receipt_machine(kind, artifact.get("path"), raw) if raw is not None else None
    if raw is not None and block is None:
        return MaterialEvidence(None, {}, "显式传入的前版原文不可解析或机器块缺失", "/input/prior/artifact")
    if kind == "milestones":
        raw_block = block
        if raw_block is not None and (artifact.get("id") != review_model.MILESTONES_ID or raw_block.get("schema") != doc_facts.MILESTONES_SCHEMA):
            _stale(problems, "/input/prior/artifact", f"前版里程碑候选身份或草案 schema 非法: {artifact.get('id')!r}")
        plan = doc_facts.plan_projection(raw_block) if raw_block is not None and not problems and _check_milestones_shape(raw_block, problems) else None
        hist_scope = doc_facts.milestone_review_scope(raw_block) if plan is not None else None
        event = doc_snapshot.milestone_confirmation(operation, rev, plan, problems, "/input/prior/artifact")
        event_block = None
        if event is not None and isinstance(event.get("prd_id"), str) and is_int(event.get("prd_rev")):
            pid, prv = event["prd_id"], event["prd_rev"]
            try:
                event_block = {"prd": {"id": pid, "rev": prv, "hash": operation.registered_content_hash_for("prd", pid, prv)}, "arch": event.get("arch")}
            except review_store.StoreError as exc:
                _stale(problems, "/input/prior/artifact", exc.detail)
        elif event is not None:
            _stale(problems, "/input/prior/artifact", "确认事件缺少本版 PRD 绑定")
        if raw_block is not None and plan is not None and event_block is not None and not problems:
            if doc_facts.milestone_upstream_pins(raw_block) != doc_facts.milestone_upstream_pins(event_block):
                _stale(problems, "/input/prior/pins", "前版里程碑原文 pins 与确认事件不一致")
            else:
                block, source_sha = raw_block, sha256_hex(raw)
        else:
            block = event_block
        if hist_scope is None and event_block is not None and not problems:
            info = operation.plan()
            if info["status"] == "io_error":
                _stale(problems, "/input/prior/artifact", f"{PLAN_PATH} 读取失败（{info['detail']}）：I/O 故障不得降级")
            elif isinstance(pdata := info["data"], dict) and sha256_hex(canonical_bytes(pdata)) == event.get("plan_digest") and isinstance(rmap := pdata.get("requirement_milestone"), Mapping):
                hist_scope = {"anchors": [], "req_refs": sorted(k for k in rmap if isinstance(k, str)), "ac_refs": [], "tasks": []}
            else:
                prd = event_block["prd"]
                psnap, perrs = operation.verified_snapshot(("prd", prd["id"], prd["rev"]), {"role": "registered", "pin_hash": prd["hash"]})
                problems.extend(perrs)
                preqs = sorted({r["req_id"] for r in (psnap.block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)}) if (not perrs and psnap is not None and isinstance(psnap.block, Mapping)) else []
                hist_scope = {"anchors": [], "req_refs": preqs, "ac_refs": [], "tasks": []} if (preqs and event.get("requirement_count") == len(preqs)) else None
            if hist_scope is None and not problems:
                _stale(problems, "/input/prior/upstream_lines", "前版里程碑缺少可核 scope，无法确证上游展示行")
    else:
        registered, errors = operation.verified_snapshot((kind, aid, rev), {"role": "registered"})
        problems.extend(errors)
        if raw is None and registered is not None:
            block = registered.block
            if registered.source_kind == "source" and registered.path == artifact.get("path") and registered.raw_sha256 == artifact.get("sha256"):
                source_sha = registered.raw_sha256
        elif block is not None:
            _verify_prior_identity(operation, kind, artifact, rev, block, problems)
            source_sha = sha256_hex(raw)
        if kind == "drawing":
            archive = operation.read_once(f"drawings/archive/{aid}.rev{rev}.md")
            archive_sha = sha256_hex(archive.raw) if archive.raw is not None else None
            reviewed_sha = artifact.get("sha256")
            signed = (
                isinstance(reviewed_sha, str) and archive_sha is not None
                and (raw is None or reviewed_sha == sha256_hex(raw))
                and drawing_archive.signed_archive_matches(operation.events(), aid, rev, reviewed_sha, archive_sha)
            )
            if archive.status == "io_error" or (archive_sha is not None and archive_sha != artifact.get("sha256") and not signed):
                _stale(problems, "/input/prior/artifact", f"归档原文与前报不符或不可读: {archive.detail}")
            elif archive.raw is not None and raw is None and not signed:
                block = doc_snapshot.receipt_machine(kind, artifact.get("path"), archive.raw)
                _verify_prior_identity(operation, kind, artifact, rev, block, problems)
                source_sha = sha256_hex(archive.raw) if block is not None else None
        if kind == "arch" and prev_rev is not None and prev_block is None:
            _stale(problems, "/input/prior", f"历史 delta 前报直接前驱 rev{prev_rev} 不可核")
    cross = None
    if kind == "drawing" and block is not None:
        cross = _historical_cross_pins_for(operation, aid, rev, block)
        if cross is None:
            _stale(problems, "/input/prior/pins", "前版跨图 pin 缺历史选版依据")
    if problems:
        return MaterialEvidence(None, {}, problems[0]["message"], problems[0]["path"])
    return _binding_materials(operation, kind, block, cross, expected_scope=hist_scope, prev_block=prev_block, raw_sha256=source_sha)


def _facts_valid(kind: str, mode: str, stage: str, operation: Any, cur_block: Mapping[str, Any], auth_pins: Sequence[Mapping[str, Any]], facts: Mapping[str, Any]) -> bool:
    if kind == "drawing":
        ap = next((p for p in auth_pins if p.get("kind") == "arch"), {})
        expected_arch = _snap_block(operation, "arch", ap["id"], ap["rev"], pin_hash=ap.get("hash")) if (operation is not None and is_int(ap.get("rev"))) else None
        return facts.get("ac_refs") == drawing_ac_refs(cur_block) and (operation is None or facts.get("arch") == expected_arch)
    if kind == "prd": return isinstance(facts.get("omissions"), list) if mode == "baseline" else (facts.get("level") == review_rubric.delta_level(stage) and isinstance(facts.get("impact"), Mapping))
    if kind == "arch": return isinstance(facts.get("candidates"), list)
    return (isinstance(ts := facts.get("to_state"), Mapping) and isinstance(ts.get("provable"), bool) and isinstance(ts.get("gaps"), list) and isinstance(facts.get("downstream_drawings"), list)) if (kind == "milestones" and mode == "delta") else True

def verify_document_receipt(report: Any, expected_artifact: Mapping[str, Any], expected_scope: Mapping[str, Any], *, file_reader: Callable[[str], bytes], raw: bytes | None = None, require_execution: bool = True, root: str | Path | None = None, upstream_excerpts: Mapping[str, Sequence[tuple[int, str]]] | None = None, expected_pins: Sequence[Mapping[str, Any]] | None = None, expected_materials: Mapping[str, str] | None = None, expected_facts: Mapping[str, Any] | None = None, expected_inherited: Mapping[tuple[str, str], Mapping[str, Any]] | None = None, expected_missing: Mapping[tuple[str, str], str] | None = None, disallow_current: Iterable[tuple[str, str]] | None = None, verify_inherited_src: Callable[[tuple[str, str], Mapping[str, Any]], bool] | None = None, trusted_exec_sha256: str | None = None, author_channel: Mapping[str, Any] | None = None, require_native: bool = False, _snap_store: Any = None, _operation: Any = None) -> dict[str, Any]:
    """从版本化收据、宿主执行事实、历史机器事实、分片证据、候选原文与原始答卷完整重放逐项覆盖（DRW-0056/T02）。"""
    store = _operation if _operation is not None else (_snap_store if _snap_store is not None else (open_operation(root) if root is not None else None))
    if not isinstance(report, Mapping):
        return _replay_failure(_finding("E_TYPE_MISMATCH", "/", "报告必须是对象"))
    report_input = report.get("input")
    if not isinstance(report_input, Mapping):
        return _replay_failure(_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "主报告缺少 input"))
    ref = report_input.get("doc_receipt")
    bound, materials = None, None
    if require_execution:
        if raw is None:
            return _replay_failure(_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt/raw", "执行重放必须提供经哈希校验的候选原文 raw"))
        ekind = expected_artifact.get("kind")
        eaid = expected_artifact.get("id")
        prev_revs: tuple[int, ...] = ()
        if store is not None and isinstance(ekind, str) and ekind in doc_facts.REQUIRED_PIN_KINDS and isinstance(eaid, str):
            try:
                prev_revs = tuple(store.registered_revisions(ekind, eaid))
            except review_store.StoreError as exc:
                return _replay_failure(_finding("E_REVIEW_RECORD_STALE", exc.path, exc.detail))
        block = doc_snapshot.receipt_machine(ekind, expected_artifact.get("path"), raw)
        materials = _binding_materials(store, ekind, block, expected_scope=expected_scope, raw_sha256=sha256_hex(raw) if block is not None else None)
        host = HostBinding(expected_artifact, trusted_exec_sha256, author_channel, raw, prev_revs=prev_revs, require_native=require_native)
        bound = _load_binding(report, file_reader, host, materials, expected_pins=expected_pins, expected_materials=expected_materials)
        if isinstance(bound, Rejected):
            return _replay_failure(_finding("E_REVIEW_RECORD_STALE", bound.path, bound.message))
        rstatus, snapshot, faults = read_prior_bytes(file_reader, bound)
        if rstatus != "ok" or snapshot != raw:
            message = faults[0]["message"] if faults else "收据绑定的原文快照缺失或与候选字节不一致"
            return _replay_failure(_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt/snapshot", message))
        raw, report, receipt = snapshot, json.loads(bound.report), json.loads(bound.receipt)
    else:
        receipt, _, error = doc_review.read_checked_json(file_reader, ref.get("path"), ref.get("sha256"), ref.get("bytes_len"), doc_review.RECEIPT_SCHEMA, "receipts") if isinstance(ref, Mapping) else (None, None, "报告缺少版本化文档执行收据绑定")
        if receipt is None:
            return _replay_failure(_finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", error))
    return _replay_document_receipt(report, receipt, expected_artifact, expected_scope, file_reader, raw, store, bound=bound, materials=materials, upstream_excerpts=upstream_excerpts, expected_pins=expected_pins, expected_materials=expected_materials, expected_facts=expected_facts, expected_inherited=expected_inherited, expected_missing=expected_missing, disallow_current=disallow_current, verify_inherited_src=verify_inherited_src)


def _replay_failure(finding):
    return {"ok": False, "code": finding["code"], "findings": [finding], "coverage": {f: [] for f in review_schema.COVERAGE_FIELDS},
            "items": [], "receipt": None, "report_sha256": "", "shard_sha_by_pair": {}, "evidence_by_pair": {}, "evidence_vis_by_pair": {}}


def _replay_document_receipt(report, receipt, expected_artifact, expected_scope, file_reader, raw, store, *, bound=None, materials=None, cur_block=None,
                             upstream_excerpts=None, expected_pins=None, expected_materials=None, expected_facts=None,
                             expected_inherited=None, expected_missing=None, disallow_current=None, verify_inherited_src=None):
    findings, empty = [], {f: [] for f in review_schema.COVERAGE_FIELDS}
    rep_sha = sha256_hex(bound.report) if bound is not None else _report_sha256(report)
    done = lambda cov, its, rec, smap, emap={}, vmap={}: {"ok": not findings, "code": findings[0]["code"] if findings else "", "findings": findings, "coverage": cov, "items": its, "receipt": rec, "report_sha256": rep_sha if not findings else "", "shard_sha_by_pair": smap, "evidence_by_pair": emap, "evidence_vis_by_pair": vmap}
    ref, rec_art = report["input"]["doc_receipt"], receipt.get("artifact")
    require_execution = bound is not None
    ex_psrc = json.loads(bound.execution).get("prior_source") if require_execution else None
    replay_up_lines, replay_up_ex, auth_pins, replay_up_snaps = {}, {}, [], {}
    if require_execution:
        auth_pins = json.loads(bound.pins)
        if cur_block is None:
            cur_block = materials.block if materials.raw_sha256 == bound.sha256 else doc_snapshot.receipt_machine(expected_artifact.get("kind"), expected_artifact.get("path"), raw)
        assert cur_block is not None
        replay_up_snaps = {path: snap for path, _ in bound.materials if (snap := materials.snapshots.get(path)) is not None}
        replay_up_ex = materials.upstream_excerpts if materials.upstream_excerpts is not None else {}
        replay_up_lines = {path: dict(rows) for path, rows in replay_up_ex.items()}
        if materials.scope != expected_scope:
            _stale(findings, "/input/doc_receipt/upstream_lines", "读后重建 scope 与签发前权威 scope 不一致")
    else:
        if receipt.get("prompt_format") != doc_review.PROMPT_FORMAT: _stale(findings, "/input/doc_receipt/prompt_format", f"收据题面格式缺省或未知: {receipt.get('prompt_format')!r}：@1 必填且必须是 {doc_review.PROMPT_FORMAT}")
        if not isinstance(rec_art, Mapping) or any(rec_art.get(k) != expected_artifact.get(k) for k in doc_review.ART_KEYS) or (raw is not None and sha256_hex(raw) != expected_artifact.get("sha256")): _stale(findings, "/input/doc_receipt/artifact", "执行收据或字节快照与候选对象不一致")
        if report["input"].get("rubric") != review_schema.RUBRIC or receipt.get("rubric") != review_schema.RUBRIC:
            _stale(findings, "/input/rubric", f"主报告或收据 rubric 必须是 {review_schema.RUBRIC}")
        if report.get("conclusion") not in review_schema.CONCLUSIONS or receipt.get("verdict") != report.get("conclusion"):
            _stale(findings, "/conclusion", "主报告 conclusion 与收据 verdict 非法或不一致")
        _replay_upstream_lines(report, receipt, expected_artifact, expected_scope, raw, upstream_excerpts, expected_pins, expected_materials, findings, operation=store)
    if c_err := doc_delta.check_content_shards(receipt.get("content_shards"), expected_artifact.get("bytes_len"), raw, expected_artifact.get("sha256")):
        _stale(findings, c_err[0], c_err[1])
    shards_trusted = require_execution
    exp_pairs = doc_review.scope_pairs(expected_scope)
    shard_lines_map, shard_texts, shard_char_bounds, shard_win_map, replay_sh, all_bkts, all_pair_shard = {}, {}, {}, {}, [], [], {}
    if raw is not None and not c_err and isinstance(receipt.get("content_shards"), list):
        try:
            shard_lines_map, shard_texts, shard_char_bounds, shard_win_map, replay_sh, all_bkts, all_pair_shard = doc_delta.replay_shard_plan(raw, receipt["content_shards"], exp_pairs, shards_trusted=shards_trusted)
        except (UnicodeError, ValueError) as exc:
            _stale(findings, "/input/doc_receipt/content_shards", f"正文分片边界或行区间非法: {exc}")
    replay_facts: dict[str, Any] | None = dict(expected_facts) if expected_facts is not None else None
    if require_execution:
        fref = receipt.get("facts_file"); f_obj, _, f_err = doc_review.read_checked_json(file_reader, fref.get("path"), fref.get("sha256"), fref.get("bytes_len"), doc_review.FACTS_SCHEMA, "facts") if isinstance(fref, Mapping) else (None, None, "收据缺少历史机器事实文件 facts_file")
        if f_obj is None or f_obj.get("artifact") != rec_art or not isinstance(f_obj.get("facts"), Mapping): _stale(findings, "/input/doc_receipt/facts_file", f_err or "历史机器事实文件与候选快照不匹配")
        elif expected_facts is not None and dict(f_obj["facts"]) != dict(expected_facts): _stale(findings, "/input/doc_receipt/facts_file", "历史机器事实文件与宿主预期事实不一致")
        elif replay_facts is None: replay_facts = dict(f_obj["facts"])
        if replay_facts is not None and cur_block is not None and not _facts_valid(str(expected_artifact.get("kind", "")), str(report.get("mode", "")), str(report.get("stage", "")), store, cur_block, auth_pins, replay_facts): _stale(findings, "/input/doc_receipt/facts_file", "历史机器事实与候选对象或阶段口径不匹配")
    e_shards = receipt.get("evidence_shards")
    if not require_execution and (rejection := check_evidence_shards(e_shards, ref, expected_artifact, receipt.get("summary"))):
        _stale(findings, rejection.path, rejection.message)
        return done(empty, [], receipt, {})
    items, seen, shard_by_pair, ev_by_pair, ev_vis_by_pair, verified_cov, verified_inh, missing_inh, current_rows = [], set(), {}, {}, {}, {f: [] for f in review_schema.COVERAGE_FIELDS}, set(), set(), []
    has_split_auth, exp_inh_set, exp_miss_set, dis_cur_set = (expected_inherited is not None or expected_missing is not None), set(expected_inherited or ()), set(expected_missing or ()), set(disallow_current or ())
    for idx, entry in enumerate(e_shards, 1):
        s_obj, _, s_err = doc_review.read_checked_json(file_reader, entry.get("path"), entry.get("sha256"), entry.get("bytes_len"), doc_review.SHARD_SCHEMA, "shards") if isinstance(entry, Mapping) else (None, None, "分片清单条目损坏"); s_art = s_obj.get("artifact") if isinstance(s_obj, Mapping) else None
        if s_obj is None or not isinstance(s_obj.get("items"), list) or not isinstance(s_art, Mapping) or s_art.get("sha256") != expected_artifact.get("sha256"): _stale(findings, f"/evidence_shards/{idx}", s_err or "证据分片快照/items 不匹配"); continue
        if (s_obj.get("shard_id") != entry.get("shard_id") or not is_int(s_obj.get("index")) or s_obj["index"] != idx or not is_int(s_obj.get("total")) or s_obj["total"] != len(e_shards)
                or len(s_obj["items"]) != entry.get("item_count") or sum(1 for it in s_obj["items"] if isinstance(it, Mapping) and it.get("status") == "covered") != entry.get("covered_count")):
            _stale(findings, f"/evidence_shards/{idx}", "证据分片正文元信息或计数与清单不一致")
            continue
        for row in s_obj["items"]:
            fld, key = (row.get("field"), doc_review.valid_item_key(row.get("key"))) if isinstance(row, Mapping) else (None, ""); pair = (str(fld or ""), key)
            if not isinstance(row, Mapping) or fld not in review_schema.COVERAGE_FIELDS or not key or pair in seen: _stale(findings, f"/evidence_shards/{idx}", f"分片项非法、键含首尾空白或重复 {pair}"); continue
            seen.add(pair); items.append(dict(row)); shard_by_pair[pair] = entry["sha256"]
            if row.get("status") != "covered": (missing_inh.add(pair) if row.get("source") == "inherited" else None); continue
            if has_split_auth and pair in exp_miss_set: _stale(findings, f"/evidence_shards/{idx}", f"应列缺口项 {key} 不得声明为 covered"); continue
            if (src_kind := row.get("source")) == "current":
                if (has_split_auth and pair in exp_inh_set) or pair in dis_cur_set: _stale(findings, f"/evidence_shards/{idx}", f"未改可继承项 {key} 不得声明为本轮 current 覆盖"); continue
                current_rows.append((idx, fld, key, row))
            elif src_kind == "inherited":
                src = row.get("inherited_from"); psrc_ok = bool(require_execution and isinstance(ex_psrc, Mapping) and isinstance(src, Mapping) and all(src.get(k) == ex_psrc.get(k) for k in ("artifact_rev", "report_sha256", "receipt_sha256")))
                if not (psrc_ok and (expected_inherited is not None or verify_inherited_src is not None) and isinstance(src, Mapping) and all(doc_review.is_hex64(src.get(h)) for h in doc_review.INHERIT_SHAS) and is_int(src.get("artifact_rev")) and 1 <= src["artifact_rev"] < expected_artifact.get("rev", 0) and (expected_inherited is None or (pair in expected_inherited and expected_inherited[pair].get("inherited_from") == src)) and (verify_inherited_src is None or verify_inherited_src(pair, src)) and row.get("verdict") == "clear"): _stale(findings, f"/evidence_shards/{idx}", f"继承项 {key} 来源元数据残缺、版本非法或与权威来源不匹配"); continue
                verified_inh.add(pair); verified_cov[fld].append(key)
            else: _stale(findings, f"/evidence_shards/{idx}", f"covered 项 {key} 含未知来源 source={src_kind!r}")
    expected_buckets, expected_prompts = {}, {}
    if require_execution and not c_err and replay_sh and raw is not None:
        non_cur = (exp_inh_set | exp_miss_set | dis_cur_set) if has_split_auth else (verified_inh | missing_inh | dis_cur_set)
        bkt_list = [[p for p in bkt if p not in non_cur] for bkt in all_bkts]
        expected_buckets = {sh["index"]: {k for _, k in bkt} for sh, bkt in zip(replay_sh, bkt_list)}
        if replay_facts is not None:
            mat_labels = sorted({str(expected_artifact.get("path", "")), *replay_up_lines})
            mk_p = lambda sh, bkt: sha256_hex(doc_review.build_doc_prompt(expected_artifact, str(report.get("mode", "")), str(report.get("stage", "")), sh, [k for _, k in bkt], auth_pins, replay_facts, mat_labels, upstream_excerpts=replay_up_ex, sort_keys=True).encode("utf-8"))
            expected_prompts = {sh["index"]: {mk_p(sh, bkt)} for sh, bkt in zip(replay_sh, bkt_list)}
    ans_shas, ans_items, merged_findings, merged_rubric, merged_arch_lines, conflicts = doc_review.verify_shard_executions(report, bound.answer_manifest, expected_artifact.get("sha256"), file_reader, expected_buckets, expected_prompts, findings) if (bound is not None and not c_err and shard_lines_map) else ({}, {}, [], {}, None, [])
    for idx, fld, key, row in current_rows:
        if require_execution:
            sidx = row.get("shard_index"); ans_row = ans_items.get(sidx, {}).get(key) if is_int(sidx) else None
            if ans_row is None or ans_shas.get(sidx) != row.get("answer_sha256") or row.get("verdict") != ans_row["verdict"] or row.get("reason") != ans_row["reason"] or row.get("evidence") != ans_row["evidence"]: _stale(findings, f"/evidence_shards/{idx}", f"本轮项 {key} 的判级/理由/引文与分片 {sidx} 原始答卷不匹配"); continue
            art_p = str(expected_artifact.get("path", ""))
            if sidx not in shard_lines_map or not (ev_res := doc_review.verify_evidence(row.get("evidence"), replay_up_lines, art_path=art_p, shard_lines=shard_lines_map[sidx]))[0]: _stale(findings, f"/evidence_shards/{idx}", f"本轮项 {key} 原文行映射缺失或引文重核失败: {ev_res[1] if sidx in shard_lines_map else sidx}"); continue
            ev_dict = dict(row["evidence"])
            ev_by_pair[(fld, key)] = ev_dict
            if ev_dict.get("material") == art_p and sidx in shard_char_bounds:
                sc, ec, sb, eb = shard_char_bounds[sidx]
                ev_vis_by_pair[(fld, key)] = {"kind": "shard", "shard_index": sidx, "start_byte": sb, "end_byte": eb, "start_char": sc, "end_char": ec, "windows": shard_win_map[sidx], "trusted": shards_trusted}
            elif isinstance(emat := ev_dict.get("material"), str) and emat in replay_up_lines:
                ev_vis_by_pair[(fld, key)] = {"kind": "upstream", "lines": dict(replay_up_lines[emat]), **({"snap": replay_up_snaps[emat]} if emat in replay_up_snaps else {})}
        verified_cov[fld].append(key)
    rebuilt, raw_cov, exp_set = {f: sorted(verified_cov[f]) for f in review_schema.COVERAGE_FIELDS}, report.get("coverage"), set(exp_pairs)
    _check_derived_receipt(report, receipt, expected_artifact, sum(len(v) for v in rebuilt.values()), len(items), len(e_shards), len(verified_inh), require_execution, findings)
    if require_execution and not c_err and shard_lines_map:
        if conflicts: _stale(findings, "/rubric", f"跨分片原始答卷存在冲突: {conflicts}")
        if report.get("findings") != merged_findings: _stale(findings, "/findings", "主报告 findings 与原始答卷重建结果不一致")
        if (report.get("rubric") or {}) != merged_rubric: _stale(findings, "/rubric", "主报告 rubric 与原始答卷重建结果不一致")
        if str(expected_artifact.get("kind", "")) == "arch" and (raw_cov.get("lines") if isinstance(raw_cov, Mapping) else None) != merged_arch_lines: _stale(findings, "/coverage/lines", "主报告 coverage.lines 与原始答卷重建结果不一致")
        if (raw_conc := report.get("conclusion")) in review_schema.PASSING_CONCLUSIONS:
            if review_schema.conclusion_from_findings(merged_findings) == "fail" or raw_conc != ("pass" if not merged_findings else "pass-with-notes") or receipt.get("verdict") != raw_conc or (any(it.get("verdict") == "finding" for it in items if it.get("status") == "covered") and not merged_findings): _stale(findings, "/conclusion", "主报告通过结论与原始答卷 findings 或项判级矛盾")
            elif cur_block is not None and replay_facts is not None and any(f.get("severity") == "block" for f in doc_review._run_rubric(str(expected_artifact.get("kind", "")), str(report.get("mode", "")), report, cur_block, replay_facts)["findings"]): _stale(findings, "/rubric", "基于原始答卷重跑 rubric 存在阻断 finding，不得声明通过")
    if not isinstance(raw_cov, Mapping): _stale(findings, "/coverage", "主报告 coverage 必须是对象")
    elif bad_cov := [f for f in review_schema.COVERAGE_FIELDS if not isinstance(raw_cov.get(f), list) or not all(isinstance(x, str) for x in raw_cov[f])]: _stale(findings, f"/coverage/{bad_cov[0]}", f"主报告 coverage.{bad_cov[0]} 必须是字符串数组")
    elif rebuilt != {f: sorted(raw_cov[f]) for f in review_schema.COVERAGE_FIELDS}: _stale(findings, "/coverage", "主报告 coverage 与分片收据重建结果不一致")
    if extra := sorted(seen - exp_set): _stale(findings, "/coverage", f"收据包含 scope 外额外项: {extra}")
    findings.extend(_finding("E_FIELD_MISSING", f"/coverage/{f}", f"重建收据缺少应审项 {k}") for f, k in sorted(exp_set) if k not in rebuilt[f])
    return done(rebuilt, items, receipt, shard_by_pair, ev_by_pair, ev_vis_by_pair)

_PRIOR_MISSING_REASON = {"unsupplied": "missing_prior_report", "rejected": "prior_evidence_stale", "missing_snapshot": "prior_evidence_unverifiable", "ok": "prior_item_not_clear"}

def _verify_prior_node(claim: Mapping[str, Any], operation: Any, replay: Callable[..., Any]) -> tuple[dict[str, Any] | None, list[dict[str, str]], str]:
    """重放/继承的唯一核验出口：先核三方身份与材料清单，再读 ``.raw``，最后调宿主重放。"""
    kind, aid, rev = str(claim.get("kind")), str(claim.get("artifact_id")), claim.get("rev")
    findings: list[dict[str, str]] = []
    rep, raw, reader = claim.get("report"), claim.get("raw"), claim.get("file_reader")
    prev_revs, state = list(claim.get("prev_revs") or ()), claim.get("state") or {}
    node_cache, mid_cache, edge_cache = state.get("node_cache", {}), state.get("mid_cache", {}), state.get("edge_cache", {})
    if not isinstance(rep, Mapping) or not isinstance(rep.get("input"), Mapping) or not callable(reader):
        _stale(findings, "/input/prior", "前报缺少输入或证据读取器")
        return None, findings, "rejected"
    p_art = rep["input"].get("artifact")
    if not isinstance(p_art, Mapping):
        _stale(findings, "/input/prior/artifact", "前报缺少制品身份")
        return None, findings, "rejected"
    prev_rev = _prev_revision(prev_revs, rev)
    history_mode = "delta" if prev_rev is not None else "baseline"
    resolved = review_inputs.prior_document_policy(operation.events(), p_art, rep,
                                                   claim.get("trusted_exec_sha256"), claim.get("author_channel"))
    host = HostBinding({"kind": kind, "id": aid, "rev": rev}, resolved.trusted_exec, resolved.author,
                       raw, history_mode, tuple(prev_revs), require_native=resolved.require_native)
    prev_block = _snap_block(operation, kind, aid, prev_rev, role="doc") if (kind == "arch" and prev_rev is not None) else None
    materials = _history_materials(operation, kind, aid, rev, p_art, raw, prev_rev=prev_rev, prev_block=prev_block)
    sealed = _load_binding(rep, reader, host, materials)
    if isinstance(sealed, Rejected):
        _stale(findings, sealed.path, sealed.message)
        return None, findings, "rejected"
    rep, receipt = json.loads(sealed.report), json.loads(sealed.receipt)
    p_art, p_ref = rep["input"]["artifact"], rep["input"]["doc_receipt"]
    rstatus, verified_raw, raw_findings = read_prior_bytes(reader, sealed)
    if rstatus == "missing":
        return None, [], "missing_snapshot"
    if rstatus != "ok" or verified_raw is None:
        return None, raw_findings, "rejected"
    p_pins = json.loads(sealed.pins)
    if materials.raw_sha256 == sealed.sha256 and materials.block is not None and materials.scope is not None:
        prior_block, prior_scope = materials.block, materials.scope
    else:
        prior_block = doc_snapshot.receipt_machine(kind, p_art["path"], verified_raw)
        if prior_block is None:
            _stale(findings, "/input/prior/artifact", "前版快照机器块不可解析")
            return None, findings, "rejected"
        _verify_prior_identity(operation, kind, p_art, rev, prior_block, findings)
        p_pin_probs: list[dict[str, str]] = []
        prior_scope, prior_pins = _scope_and_pins(operation, kind, prior_block, prev_block, p_pin_probs, declared_pins=p_pins)
        if p_pin_probs or prior_pins != p_pins:
            _stale(findings, "/input/prior/pins", p_pin_probs[0]["message"] if p_pin_probs else "已读前版的 pins 与签发依据不一致")
            return None, findings, "rejected"
        if findings:
            return None, findings, "rejected"
    prior_text = verified_raw.decode("utf-8")
    pri_map = {(pin["kind"], pin["id"]): pin for pin in p_pins}
    pri_digests = _cached_item_digests(state.setdefault("dig_cache", {}), rev, kind, prior_block)
    pri_path, inh_ev, inh_origin, hist_dis_cur = str(p_art.get("path") or ""), {}, {}, set(); pri_tinfo = doc_materials.text_info(kind, prior_text, pri_path); assert pri_tinfo is not None
    pri_upstream = doc_materials.upstream_index(materials.snapshots)
    pri_node = {"rev": rev, "block": prior_block, "pin_map": pri_map, "item_digests": dict(pri_digests), "tinfo": pri_tinfo, "upstream": pri_upstream}

    def _ensure_anc(srev: int) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
        if srev not in node_cache:
            ancestor = (state.get("chain") or {}).get(srev)
            if isinstance(ancestor, Mapping):
                node, node_findings, nstatus = verify_node({**ancestor, "rev": srev, "kind": kind, "artifact_id": aid, "prev_revs": prev_revs, "state": state}, operation, replay)
                _remember_node(node_cache, srev, node, node_findings, nstatus)
        return node_cache.get(srev, (None, [], "unsupplied"))[:2]

    psrc = json.loads(sealed.execution).get("prior_source")
    if prev_rev is not None:
        prev_node, pn_f = _load_mid_node(operation, kind, aid, prev_rev, prev_revs, state.get("chain") or {}, state, replay)
        if prev_node is None:
            findings.extend(pn_f or [_finding("E_REVIEW_RECORD_STALE", "/input/prior", f"历史 delta 前报直接前驱 rev{prev_rev} 不可核")])
            return None, findings, "rejected"
        prev_pin_st = pins_status(kind, prior_block, pri_map, prev_node.get("pin_map"), pri_upstream, prev_node.get("upstream"))
        src_r = psrc["artifact_rev"]; src_an, _ = _ensure_anc(src_r)
        if src_an is not None and (sha256_hex(canonical_bytes(src_an["report"])) != psrc["report_sha256"] or not isinstance(src_an["ref"], Mapping) or src_an["ref"].get("sha256") != psrc["receipt_sha256"]): _stale(findings, "/input/prior", "前报实际采用来源摘要与 prior_chain 节点不匹配"); return None, findings, "rejected"
        src_clear = {(it["field"], it["key"]) for it in src_an["verified"]["items"] if it.get("status") == "covered" and it.get("verdict") == "clear"} if src_an is not None else set()
        def _s4_cur_ok(pair: tuple[str, str]) -> bool:
            if src_an is None or pair not in src_clear or (onode := (node_cache.get(orig_r, (None, [], "unsupplied"))[0] if (orig_r := src_an["origin_by_pair"].get(pair, src_r)) != src_r else src_an)) is None: return False
            hnodes, _ = prepare_hop_nodes(operation, kind, aid, orig_r, rev, prev_revs, onode, pri_node, state.get("chain") or {}, state, replay)
            return hnodes is not None and prove_hops(hnodes, src_an["evidence_by_pair"].get(pair), edge_cache, kind=kind) == "cur_changed"
        hist_dis_cur.update(p for p in scope_pairs(prior_scope) if bool(pri_digests.get(p)) and pri_digests.get(p) == prev_node["item_digests"].get(p) and (prev_pin_st == "unverifiable" or (prev_pin_st == "eq" and not _s4_cur_ok(p))))
    def _verify_edge(pair: tuple[str, str], src: Mapping[str, Any]) -> bool:
        if not isinstance(psrc, Mapping) or any(src.get(k) != psrc[k] for k in ("artifact_rev", "report_sha256", "receipt_sha256")) or not is_int(srev := src.get("artifact_rev")) or srev < 1 or srev >= rev or (prev_revs and srev not in prev_revs): return False
        if (af_res := _ensure_anc(srev))[0] is None: findings.extend(f for f in af_res[1] if f not in findings); return False
        anode = af_res[0]
        if sha256_hex(canonical_bytes(anode["report"])) != src.get("report_sha256") or not isinstance(anode["ref"], Mapping) or anode["ref"].get("sha256") != src.get("receipt_sha256") or anode["artifact"].get("sha256") != src.get("artifact_sha256"): return False
        clear_p, anc_ev = {(it["field"], it["key"]) for it in anode["verified"]["items"] if it.get("status") == "covered" and it.get("verdict") == "clear"}, anode["evidence_by_pair"].get(pair)
        if pair not in clear_p or anode["verified"]["shard_sha_by_pair"].get(pair) != src.get("shard_sha256") or anode["item_digests"].get(pair) != src.get("item_digest"): return False
        hnodes, _ = prepare_hop_nodes(operation, kind, aid, srev, rev, prev_revs, anode, pri_node, state.get("chain") or {}, state, replay, out_findings=findings)
        if hnodes is None or prove_hops(hnodes, {**(anc_ev or {}), "pair": pair}, edge_cache, kind=kind) != "ok": return False
        inh_ev[pair], inh_origin[pair] = anc_ev, anode["origin_by_pair"].get(pair, srev); return True
    if not callable(replay): _stale(findings, "/input/prior", "缺少宿主受信收据校验回调：前报不得继承"); return None, findings, "rejected"
    ver = replay(rep, receipt, p_art, prior_scope, reader, verified_raw, operation, bound=sealed, materials=materials, cur_block=prior_block,
                 expected_facts=claim.get("facts"), disallow_current=hist_dis_cur or None, verify_inherited_src=_verify_edge)
    if not ver["ok"]: findings.extend(f for f in ver["findings"] if f not in findings); return None, findings, "rejected"
    ev_vis = ver.get("evidence_vis_by_pair") or {}
    normed = {pair: _norm_evidence(operation, pair, ev, pri_path, pri_tinfo, pri_map, vis=ev_vis.get(pair)) for pair, ev in ver["evidence_by_pair"].items()}
    if any(isinstance(v, Mapping) and v.get("stale") for v in normed.values()): _stale(findings, "/input/materials", "上游展示快照与归属缓存绑定矛盾"); return None, findings, "rejected"
    return {"report": rep, "artifact": dict(p_art), "ref": p_ref, "block": prior_block, "pin_map": pri_map, "scope": prior_scope, "raw": verified_raw, "tinfo": pri_tinfo, "verified": ver, "pins": p_pins, "item_digests": pri_digests, "upstream": pri_upstream, "evidence_by_pair": {**inh_ev, **normed}, "origin_by_pair": {**inh_origin, **{pair: rev for pair in ver["evidence_by_pair"]}}}, [], "ok"

def verify_node(claim, operation, replay):
    """编排端：核一个前驱版本（收据 / 执行事实 / 身份 / 字节），返回节点、阻断 finding 与显式状态。"""
    return _verify_prior_node(claim, operation, replay)

def _check_prior_inputs(operation, kind: str, mode: str, artifact: Mapping[str, Any], cand_snap: VerifiedSnapshot, scope: Mapping[str, Any], cur_map: dict[tuple[str, str], dict[str, Any]] | None, cur_up: Mapping[tuple[str, str], dict[str, Any]], baseline_block: Mapping[str, Any] | None, base_pin_map_pre: Mapping[tuple[str, str], Mapping[str, Any]] | None, base_up_pre: Mapping[tuple[str, str], dict[str, Any]] | None, prev_revs: list[int], curr_d: Mapping[tuple[str, str], str], prior_report: Any, node: dict[str, Any] | None, p_rev: int | None, prior_status: str, findings: list[dict[str, str]], state: dict[str, Any], replay: Callable[..., Any], chain: Mapping[int, Mapping[str, Any]]) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, Any]], list[tuple[str, str]], dict[tuple[str, str], str], dict[tuple[str, str], str]]:
    block, base_rev = cand_snap.block or {}, _prev_revision(prev_revs, artifact["rev"])
    base_d = _cached_item_digests(state["dig_cache"], base_rev, kind, baseline_block) if base_rev is not None and baseline_block is not None else {}
    base_present = ({("req_refs", r["req_id"]) for r in (baseline_block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)} | {("ac_refs", a["ac_id"]) for a in (baseline_block.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}) if (kind == "prd" and isinstance(baseline_block, Mapping)) else set(base_d)
    base_pin_map, base_up, base_pin_unverifiable = base_pin_map_pre, base_up_pre, False
    if baseline_block is not None and base_rev is not None and base_pin_map is None:
        if node is not None and p_rev == base_rev: base_pin_map, base_up = node["pin_map"], node["upstream"]
        else:
            bp_probs, b_decl = [], None
            if kind == "drawing":
                b_decl = _historical_cross_pins_for(operation, artifact["id"], base_rev, baseline_block)
            if kind != "drawing" or b_decl is not None:
                base_prev = _prev_revision(prev_revs, base_rev)
                previous = _snap_block(operation, kind, artifact["id"], base_prev, role="doc") if (kind == "arch" and base_prev is not None) else None
                _, b_pins = _scope_and_pins(operation, kind, baseline_block, previous, bp_probs, declared_pins=b_decl); base_pin_map = _verified_pin_map(operation, b_pins, b_pins, bp_probs, "/input/pins") if not bp_probs else None
            base_pin_unverifiable = base_pin_map is None
            base_up = _node_upstream(operation, base_pin_map) if base_pin_map else None
    effective_status = "unsupplied" if prior_report is None else ("rejected" if findings else prior_status)
    base_pin_st = "unverifiable" if (baseline_block is None or base_pin_unverifiable) else pins_status(kind, block, cur_map, base_pin_map, cur_up, base_up)
    pins_eq, prior_clear = bool(effective_status == "ok" and node is not None and pins_status(kind, block, cur_map, node["pin_map"], cur_up, node.get("upstream")) == "eq"), ({(it["field"], it["key"]) for it in node["verified"]["items"] if it.get("status") == "covered" and it.get("verdict") == "clear"} if node is not None else set())
    prior_sha, rec_sha, smap = (sha256_hex(canonical_bytes(node["report"])), (node["ref"] or {}).get("sha256", "") if isinstance(node["ref"], Mapping) else "", node["verified"]["shard_sha_by_pair"]) if node is not None else ("", "", {})
    cur_node = {"rev": artifact["rev"], "block": block, "pin_map": cur_map or {}, "item_digests": dict(curr_d), "tinfo": cand_snap.tinfo, "upstream": cur_up}
    inherited, delta_current, delta_missing = {}, [], {}
    for pair in scope_pairs(scope):
        if mode != "delta": delta_current.append(pair); continue
        if baseline_block is None or not (cd := curr_d.get(pair)) or (pair in base_present and not base_d.get(pair)): delta_missing[pair] = "prior_evidence_unverifiable"; continue
        if pair not in base_present or base_d.get(pair) != cd or base_pin_st == "changed": delta_current.append(pair); continue
        if base_pin_st != "eq": delta_missing[pair] = "prior_pins_unverifiable"; continue
        if effective_status == "ok" and node is not None and p_rev is not None and pair in prior_clear:
            orig_r = node["origin_by_pair"].get(pair, p_rev); onode = (state["node_cache"].get(orig_r, (None, [], "unsupplied"))[0] if orig_r != p_rev else node)
            hnodes, hst = prepare_hop_nodes(operation, kind, artifact["id"], orig_r, artifact["rev"], prev_revs, onode, cur_node, chain, state, replay, out_findings=findings) if onode is not None else (None, "unverifiable")
            hop = prove_hops(hnodes, {**((node["evidence_by_pair"].get(pair)) or {}), "pair": pair}, state.get("edge_cache"), kind=kind) if hnodes is not None else hst
            if hop == "ok": inherited[pair] = {"field": pair[0], "key": pair[1], "status": "covered", "source": "inherited", "verdict": "clear", "reason": "unchanged_inherited_from_verified_prior", "inherited_from": {"report_sha256": prior_sha, "receipt_sha256": rec_sha, "shard_sha256": smap.get(pair, ""), "artifact_rev": node["artifact"]["rev"], "artifact_sha256": node["artifact"]["sha256"], "item_digest": curr_d[pair]}}
            elif hop == "cur_changed": delta_current.append(pair)
            else: delta_missing[pair] = {"stale": "prior_evidence_stale", "pins_unverifiable": "prior_pins_unverifiable", "unverifiable": "prior_evidence_unverifiable"}.get(hop, "prior_chain_changed_intermediate")
        else: delta_missing[pair] = _PRIOR_MISSING_REASON[effective_status]
    final_status = "unsupplied" if prior_report is None else ("rejected" if findings else prior_status)
    p_src = {"artifact_rev": node["artifact"]["rev"], "report_sha256": prior_sha, "receipt_sha256": rec_sha} if (final_status == "ok" and node is not None) else None
    return {"supplied": prior_report is not None, "ok": not findings, "receipt_verified": final_status == "ok", "missing_snapshot": final_status == "missing_snapshot", "findings": findings, "pins_equivalent": pins_eq, "prior_artifact": node["artifact"] if node is not None else None, "prior_source": p_src, "prior_scope": node["scope"] if node is not None else None, "prior_raw": node["raw"] if node is not None else None}, inherited, delta_current, delta_missing, base_d

def document_receipt_inputs(root: str | Path, artifact_type: str, artifact_path: str, raw: bytes, *, prior_report: Any = None, prior_artifact_raw: bytes | None = None, prior_file_reader: Callable[[str], bytes] | None = None, prior_chain: Mapping[int, Mapping[str, Any]] | None = None, prior_facts: Mapping[str, Any] | None = None, prior_trusted_exec_sha256: str | None = None, prior_author_channel: Mapping[str, Any] | None = None, max_prompt_bytes: int = doc_review.DEFAULT_PROMPT_BYTES, prior_loader=None) -> dict[str, Any]:
    """生产与消费重放共用的权威候选身份、scope/pins、三类分流、上游材料、机器事实与前报核对边界（DRW-0056/T02）。"""
    root_path, rel_path, fail = Path(root), artifact_path.replace("\\", "/"), (lambda fs: {"ok": False, "code": fs[0]["code"], "findings": fs})
    if artifact_type not in ("prd", "arch", "drawing", "milestones"): return fail([_finding("E_FIELD_OUT_OF_RANGE", "/type", f"非文档评审类型: {artifact_type!r}")])
    try: text = raw.decode("utf-8")
    except UnicodeError as exc: return fail([_finding("E_TYPE_MISMATCH", "/artifact", f"候选字节不是 UTF-8: {exc}")])
    block, parse_probs = _parse_doc_block(artifact_type, rel_path, text)
    if block is None or parse_probs: return fail(parse_probs or [_finding("E_FIELD_MISSING", "/artifact", "候选文件缺少可解析机器块")])
    if (artifact_type == "drawing" and (rel_path.endswith(".json") or block.get("schema") == drawing_registry.ARTIFACT_SCHEMA)) or (artifact_type == "milestones" and block.get("schema") != doc_facts.MILESTONES_SCHEMA): return fail([_finding("E_REVIEW_RECORD_STALE", "/artifact", "图纸注册 JSON 投影或已确认计划 JSON 不能作为受评正文候选")])
    # R33：一次操作拥有材料、注册表、事件视图与计划首读；事实函数只消费这些已验值。
    operation = open_operation(root_path)
    operation.remember(rel_path, raw)
    plan = plan_state(operation)
    if plan.get("error"): return fail([plan["error"]])
    candidate_hash = review_model._draft_hash(root_path, artifact_type, rel_path, block=block) if artifact_type != "milestones" else None
    ident = review_model.identify(artifact_type, rel_path, root=root_path)
    revisions = operation.registered_revisions("milestones", review_model.PLAN_ID) if artifact_type == "milestones" else (operation.registered_revisions(ident[0], ident[1]) if ident is not None else None)
    try: machine = review_model.candidate_axes(root_path, artifact_type, rel_path, block=block, content_hash=candidate_hash, plan_milestones=plan["milestones"], events=operation.events(), registered_revisions=revisions, registered_hash=operation.registered_content_hash_for)
    except (review_model.AxisError, review_store.StoreError) as exc: return fail([_finding(exc.code, exc.path, exc.detail)])
    if artifact_type == "milestones" and (machine["artifact_id"] != review_model.MILESTONES_ID or not _check_milestones_shape(block, shape_f := [])): return fail([_finding("E_REVIEW_RECORD_STALE", "/artifact", f"里程碑受评候选身份必须是 {review_model.MILESTONES_ID}，不得使用 {machine['artifact_id']!r}")] if machine["artifact_id"] != review_model.MILESTONES_ID else shape_f)
    if artifact_type == "prd" and (bad_acc := ([_finding("E_TYPE_MISMATCH", f"/{sec}", f"PRD {sec} 必须是数组") for sec in ("requirements", "acceptance") if sec in block and not isinstance(block[sec], list)] or [_finding("E_TYPE_MISMATCH", f"/requirements/{i}/acceptance", "PRD 需求 acceptance 必须是字符串数组") for i, r in enumerate(block.get("requirements") or ()) if isinstance(r, Mapping) and "acceptance" in r and (not isinstance(r["acceptance"], list) or not all(isinstance(a, str) for a in r["acceptance"]))])): return fail(bad_acc)
    if artifact_type == "arch" and (bad_arch := ([_finding("E_TYPE_MISMATCH", f"/{sec}", f"ARCH {sec} 必须是数组") for sec in ("components", "modules", "adrs", "layers") if sec in block and not isinstance(block[sec], list)] or [_finding("E_TYPE_MISMATCH", f"/{sec}/{i}", f"ARCH {sec}[{i}] 必须是对象") for sec in ("components", "modules", "adrs") for i, it in enumerate(block.get(sec) or ()) if not isinstance(it, Mapping)] or [_finding("E_TYPE_MISMATCH", f"/{sec}/{i}/{f}", f"ARCH {sec}.{f} 形状非法") for sec, s_ks, l_ks in (("components", ("id",), ("req_refs",)), ("modules", ("id", "component"), ()), ("adrs", (), ("req_refs", "components", "modules"))) for i, it in enumerate(block.get(sec) or ()) for f in (*s_ks, *l_ks) if f in it and ((not isinstance(it[f], str)) if f in s_ks else (not isinstance(it[f], list) or not all(isinstance(x, str) for x in it[f])))])): return fail(bad_arch)
    digest, prev_revs, fact_findings = sha256_hex(raw), list(machine.get("previous_revisions") or ()), []
    artifact = {"kind": machine["kind"], "id": machine["artifact_id"], "rev": machine["revision"], "label": rel_path, "path": rel_path, "sha256": digest, "bytes_len": len(raw)}
    cand_snap = VerifiedSnapshot(artifact_type, artifact["id"], artifact["rev"], rel_path, "source", raw, digest, "", text, block, doc_materials.text_info(artifact_type, text, rel_path, source_kind="source"), raw_trusted=True)
    operation.candidate = (artifact_type, artifact["id"], artifact["rev"], rel_path)
    operation.snaps[(artifact_type, artifact["id"], artifact["rev"], "doc", False)] = (cand_snap, [])
    state = {"node_cache": {}, "mid_cache": {}, "edge_cache": {}, "dig_cache": {}}
    curr_d = _cached_item_digests(state["dig_cache"], artifact["rev"], artifact_type, block)
    prior_findings, node, prior_status = [], None, ("unsupplied" if prior_report is None else "rejected")
    p_art = (prior_report.get("input") or {}).get("artifact") if isinstance(prior_report, Mapping) and isinstance(prior_report.get("input"), Mapping) else None
    p_rev = p_art.get("rev") if isinstance(p_art, Mapping) else None
    if prior_report is not None:
        if machine["mode"] != "delta": _stale(prior_findings, "/input/prior", "非 delta 模式不得绑定前报继承")
        elif not isinstance(p_art, Mapping) or p_art.get("kind") != artifact["kind"] or p_art.get("id") != artifact["id"] or not is_int(p_rev) or p_rev < 1 or p_rev >= artifact["rev"] or (prev_revs and p_rev not in prev_revs): _stale(prior_findings, "/input/prior/artifact", f"前报绑定与当前候选 ({artifact['kind']},{artifact['id']},rev{artifact['rev']}) 不兼容")
    discovered = prior_loader(operation.events(), artifact, prev_revs) if prior_loader is not None and prev_revs and machine["mode"] == "delta" else {}
    if discovered and prior_report is None:
        prior_report, p_rev, prior_status, prior_file_reader, prior_trusted_exec_sha256, prior_author_channel = review_inputs.prior_claim(discovered, prev_revs[-1])
    direct = {"rev": p_rev, "report": prior_report, "raw": prior_artifact_raw, "file_reader": prior_file_reader, "facts": prior_facts, "trusted_exec_sha256": prior_trusted_exec_sha256, "author_channel": prior_author_channel} if isinstance(prior_report, Mapping) else None
    chain, merge_problems = merge_prior_chain(direct, prior_chain, previous_revisions=prev_revs, discovered=discovered)
    prior_findings.extend(merge_problems)
    chain = chain or {}
    state["chain"] = chain
    if not prior_findings and chain and isinstance(p_rev, int) and p_rev in chain:
        node, node_findings, prior_status = verify_node({**chain[p_rev], "rev": p_rev, "kind": artifact_type, "artifact_id": artifact["id"], "prev_revs": prev_revs, "state": state}, operation, _replay_document_receipt)
        _remember_node(state["node_cache"], p_rev, node, node_findings, prior_status)
        prior_findings.extend(state["node_cache"][p_rev][1])
    baseline_block, base_pin_map_pre, base_up_pre = None, None, None
    if (base_rev := _prev_revision(prev_revs, artifact["rev"])) is not None:
        if base_rev not in state["node_cache"] and isinstance(chain.get(base_rev), Mapping):
            bnode, bfindings, bstatus = verify_node({**chain[base_rev], "rev": base_rev, "kind": artifact_type, "artifact_id": artifact["id"], "prev_revs": prev_revs, "state": state}, operation, _replay_document_receipt)
            _remember_node(state["node_cache"], base_rev, bnode, bfindings, bstatus)
        bnode, bnf, _ = state["node_cache"].get(base_rev, (None, [], "unsupplied"))
        if bnode is not None and not bnf: baseline_block, base_pin_map_pre, base_up_pre = (doc_facts.plan_projection(dict(bnode["block"])) if artifact_type == "milestones" else bnode["block"]), bnode["pin_map"], bnode["upstream"]
        else:
            if bnf and p_rev != base_rev: prior_findings.extend(f for f in bnf if f not in prior_findings)
            bsnap, b_stale = operation.verified_snapshot((artifact_type, artifact["id"], base_rev), {"role": "doc"})
            if b_stale: fact_findings.extend(b_stale)
            elif bsnap is None or bsnap.block is None: fact_findings.append(_facts_problem(f"{artifact_type}/{artifact['id']}.rev{base_rev}", f"已注册前版 rev{base_rev} 机器块不可读：delta 范围与影响面算不出"))
            else: baseline_block = bsnap.block
    scope, pins = _scope_and_pins(operation, artifact_type, block, baseline_block, fact_findings)
    fact_findings.extend(_finding("E_FIELD_MISSING", "/input/pins", f"{artifact_type} 候选缺少必需上游 {rk} pin") for rk in doc_facts.missing_pin_kinds(artifact_type, pins))
    cur_pin_map = _verified_pin_map(operation, pins, pins, fact_findings, "/input/pins")
    facts: dict[str, Any] = {}
    if artifact_type == "prd":
        if machine["mode"] == "baseline":
            if plan["present"]: cands, probs = prd_omission_candidates(root_path, session=operation)
            else:
                documents, read_problems = coverage_documents(operation); cands, probs = doc_facts.prd_omissions(block, documents); probs = [*read_problems, *probs]
            facts["omissions"] = cands; fact_findings.extend(probs)
        else:
            facts["level"], diff_info = review_rubric.delta_level(machine["stage"]), (slice_digest.impact_report(dict(baseline_block), dict(block)) if isinstance(baseline_block, Mapping) else {"req_refs": [], "ac_refs": []})
            if plan["present"]:
                imp = doc_facts.prd_delta_impact(verified_impact_inputs(operation), diff_info["req_refs"], (), facts["level"]); fact_findings.extend(imp.get("problems") or ()); facts["impact"] = {k: v for k, v in imp.items() if k != "problems"}
            else: facts["impact"] = {}
    elif artifact_type == "arch":
        prd_pin = next((p for p in pins if p.get("kind") == "prd"), {}); prd_b = _snap_block(operation, "prd", prd_pin["id"], prd_pin["rev"], pin_hash=prd_pin.get("hash")) if isinstance(prd_pin.get("id"), str) and is_int(prd_pin.get("rev")) else None
        if prd_b is None: fact_findings.append(_facts_problem("prd/", f"已注册 PRD {prd_pin.get('id')} rev{prd_pin.get('rev')} 读不到：ARCH 候选集算不出"))
        d_blocks, d_probs = latest_drawings(operation); fact_findings.extend(d_probs); facts["candidates"] = doc_facts.arch_omission_candidates(prd_b or {}, block, d_blocks)
    elif artifact_type == "drawing":
        arch_pin = next((p for p in pins if p.get("kind") == "arch"), {}); facts["ac_refs"], facts["arch"] = drawing_ac_refs(block), (_snap_block(operation, "arch", arch_pin["id"], arch_pin["rev"], pin_hash=arch_pin.get("hash")) if isinstance(arch_pin.get("id"), str) and is_int(arch_pin.get("rev")) else None)
        if facts["arch"] is None: fact_findings.append(_facts_problem("arch/", f"已注册 ARCH {arch_pin.get('id')} rev{arch_pin.get('rev')} 读不到：图纸四问不可核"))
    elif artifact_type == "milestones" and machine["mode"] == "delta":
        prd_pin = next((p for p in pins if p.get("kind") == "prd"), {}); prd_b = _snap_block(operation, "prd", prd_pin["id"], prd_pin["rev"], pin_hash=prd_pin.get("hash")) if isinstance(prd_pin.get("id"), str) and is_int(prd_pin.get("rev")) else None
        base_pin = doc_facts.plan_pin(baseline_block, "prd") if isinstance(baseline_block, Mapping) else None; base_prd_b = _snap_block(operation, "prd", base_pin[0], base_pin[1]) if base_pin is not None else None
        d_blocks, d_probs = latest_drawings(operation); fact_findings.extend(d_probs); facts.update(doc_facts.milestone_delta_facts(block, baseline_block, prd_b, base_prd_b, d_blocks, fact_findings))
    up_mats, up_excerpts, up_snaps = doc_materials.upstream_material_excerpts(operation, pins, scope, block, fact_findings)
    upstream_materials = doc_materials.upstream_material_rows(up_snaps)
    cur_shards, cur_pair_shard, plan_err = doc_review.plan_content_shards(artifact, machine["mode"], machine["stage"], pins, facts, up_excerpts, {k: dict(v) for k, v in up_excerpts.items()}, text, doc_review.scope_pairs(scope), max_prompt_bytes=max_prompt_bytes)
    cur_up = doc_materials.upstream_index(up_snaps) if cur_pin_map else {}
    prior_check, inherited, delta_current, delta_missing, base_d = _check_prior_inputs(operation, artifact_type, machine["mode"], artifact, cand_snap, scope, cur_pin_map, cur_up, baseline_block, base_pin_map_pre, base_up_pre, prev_revs, curr_d, prior_report, node, p_rev, prior_status, prior_findings, state, _replay_document_receipt, state["chain"])
    all_findings, shard_plan = list(prior_check["findings"]) + fact_findings, ({"max_prompt_bytes": max_prompt_bytes, "shard_method": doc_review.SHARD_METHOD, "artifact_sha256": digest, "body_shards": cur_shards, "pair_shard": cur_pair_shard} if not plan_err else None)
    return {"ok": not all_findings, "code": all_findings[0]["code"] if all_findings else "", "findings": all_findings, "artifact": artifact, "axes": machine, "block": block, "scope": scope, "pins": pins, "materials": {rel_path: digest, **up_mats}, "materials_text": {rel_path: text}, "upstream_materials": upstream_materials, "upstream_excerpts": up_excerpts, "machine_facts": facts, "item_digests": curr_d, "previous_item_digests": base_d, "prior_check": prior_check, "inherited": inherited, "delta_current": delta_current, "delta_missing": delta_missing, "shard_plan": shard_plan}
