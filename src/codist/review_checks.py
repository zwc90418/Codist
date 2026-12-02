"""评审输入绑定、coverage、stale、三道门与文档收据输入边界（REQ-129/131/208）。"""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import (
    arch_schema, closure_model, doc_review, drawing_parse, drawing_registry,
    milestones, prd_parse, review_debt, review_model, review_rubric,
    review_schema, review_store, slice_digest,
)
from .canonical import canonical_bytes, sha256_hex
from .ledger_store import Ledger

PLAN_PATH = milestones.PLAN_PATH

#: 本模块会返回的拒绝码（都在既有码表里登记）。
CODES = frozenset({
    "E_FIELD_MISSING",
    "E_FIELD_OUT_OF_RANGE",
    "E_REVIEW_RECORD_STALE",
    "E_TYPE_MISMATCH",
})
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
        if pin_only and (problem := _explicit_pin_problem(pin)) is not None:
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

def _check_artifact_content(
    root: str | Path, artifact: Mapping[str, Any], findings: list[dict[str, str]]
) -> None:
    """从注册事实复核被评制品内容与事件冲突（不拿当前文件自证）。"""
    if artifact.get("kind") in _EVENT_KINDS:
        try:
            # 只做冲突/形状检查；返回空表（该类已有事件但本 id 没有）不在这里判，
            # 因为评审输入允许 registry-only 的离线夹具（与 `_check_pins` 的兼容口径同）。
            _event_registrations(root, artifact["kind"], artifact["id"])
        except review_store.StoreError as exc:
            _stale(
                findings, "/input/artifact",
                f"被评制品的注册事实不可核（{exc.detail}）：当前文件不能自证是注册内容",
            )
            return
    try:
        review_store.registered_content_hash(
            root, artifact["kind"], artifact["id"], artifact["rev"],
        )
    except review_store.StoreError as exc:
        _stale(
            findings, "/input/artifact",
            f"已注册内容哈希复核失败：{exc.detail}；当前文件不能自证是注册内容",
        )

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

def _resolve_cross_drawing_pins(
    root: str | Path, targets: Sequence[tuple[str, int | None]],
    declared_pins: Any, findings: list[dict[str, str]],
) -> list[dict[str, Any]]:
    decl = {
        p["id"]: p for p in (declared_pins if isinstance(declared_pins, list) else ())
        if isinstance(p, Mapping) and p.get("kind") == "drawing" and _explicit_pin_problem(p) is None
    }
    extra: list[dict[str, Any]] = []
    for tid, explicit_rev in targets:
        trev = explicit_rev
        if trev is None:
            latest_rev = review_store.latest_revision(root, "drawing", tid)
            if latest_rev is None:
                findings.append(_finding("E_FIELD_MISSING", "/input/pins", f"跨图依赖 {tid} 没有已注册版本：目标版本不可核"))
                continue
            dpin = decl.get(tid)
            if dpin is not None:
                try:
                    h = review_store.registered_content_hash(root, "drawing", tid, dpin["rev"])
                    extra.append({"kind": "drawing", "id": tid, "rev": dpin["rev"], "hash": h})
                    continue
                except review_store.StoreError:
                    pass
            trev = latest_rev
        try:
            h = review_store.registered_content_hash(root, "drawing", tid, trev)
        except review_store.StoreError as exc:
            findings.append(_finding("E_FIELD_MISSING", "/input/pins", f"跨图依赖 {tid} rev{trev} 不可核（{exc.detail}）：必需上游 pin 无法确定"))
            continue
        extra.append({"kind": "drawing", "id": tid, "rev": trev, "hash": h})
    return extra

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
    return _resolve_cross_drawing_pins(root, targets, declared_pins, findings)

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
        base = list(base) + _extra_drawing_pins(
            root, blk, pins, findings,
            aid=artifact.get("id"), rev=artifact.get("rev"), path_hint=artifact.get("path"),
        )
    return base

def _required_pin_missing(required: Mapping[str, Any], pins: Any, findings: list[dict[str, str]]) -> None:
    declared = {
        (pin["kind"], pin["id"], pin["rev"], pin["hash"])
        for pin in (pins if isinstance(pins, list) else [])
        if isinstance(pin, Mapping) and _explicit_pin_problem(pin) is None
    }
    if (required["kind"], required["id"], required["rev"], required["hash"]) not in declared:
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/pins",
            f"上游 pin 缺失或被改：已注册制品声明的 {required['id']} rev{required['rev']}（{required['hash']}）不在报告的 pins 里；删 pin 不能绕过上游 stale（AC-154/c2）",
        ))

_PIN_KINDS = frozenset({"prd", "arch", "drawing", "milestones"})
_PIN_HASH = re.compile(r"[0-9a-f]{64}\Z")

def _explicit_pin_problem(pin: Any) -> str | None:
    """显式必需 pin 形状判定；坏形状给可读原因，不进集合查找。"""
    if not isinstance(pin, Mapping):
        return "每条必需 pin 必须是 {kind,id,rev,hash} 对象"
    if missing := [key for key in ("kind", "id", "rev", "hash") if key not in pin]:
        return f"必需 pin 缺 {missing}"
    if not isinstance(pin["kind"], str) or pin["kind"] not in _PIN_KINDS:
        return f"必需 pin 的 kind 必须是 {sorted(_PIN_KINDS)}，实际 {pin['kind']!r}"
    if not isinstance(pin["id"], str) or not pin["id"].strip():
        return "必需 pin 的 id 必须是非空字符串"
    rev = pin["rev"]
    if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
        return "必需 pin 的 rev 必须是 ≥1 的整数（布尔不算）"
    if not isinstance(pin["hash"], str) or _PIN_HASH.fullmatch(pin["hash"]) is None:
        return "必需 pin 的 hash 必须是 64 位小写十六进制"
    return None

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

def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None

def _plan(root: str | Path) -> dict[str, Any]:
    data = _read_json(Path(root) / PLAN_PATH)
    return data or {}

def _plan_pin(plan: Mapping[str, Any], key: str) -> tuple[str, int] | None:
    value = plan.get(key)
    if not isinstance(value, Mapping):
        return None
    identifier, revision = value.get("id"), value.get("rev")
    if isinstance(identifier, str) and isinstance(revision, int):
        return identifier, revision
    return None

def _prd_machine(root: str | Path, prd_id: str, revision: int) -> dict[str, Any] | None:
    """已注册 PRD 快照里的机器块（``machine``）；读不到返回 ``None``。"""
    data = _read_json(Path(root) / "prd" / f"{prd_id}.rev{revision}.json")
    machine = data.get("machine") if data is not None else None
    return machine if isinstance(machine, dict) else None

def _arch_block(root: str | Path, arch_id: str, revision: int) -> dict[str, Any] | None:
    """已注册 ARCH 快照的机器块；读不到或解析不了返回 ``None``。"""
    path = Path(root) / "arch" / f"{arch_id}.rev{revision}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    block, _findings = arch_schema.parse(text)
    return block

def _facts_problem(path: str, message: str) -> dict[str, str]:
    """机器事实读不了的统一拒绝（fail-closed，不把读取失败当成空集合）。"""
    return review_rubric.finding("E_RUBRIC_FACTS_UNREADABLE", path, message)

def _latest_drawings(
    root: str | Path,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """每张图纸的最新已注册快照与读取缺口（以账本 drawing.validated 为准）。"""
    try:
        entries = drawing_registry.load_registry(Path(root))
    except (RuntimeError, OSError, ValueError) as exc:
        return [], [_facts_problem("drawings/REGISTRY.json", f"图纸注册表读不了（{type(exc).__name__}: {exc}）：影响面与 ARCH 候选集算不出，不得按“没有图纸”放行")]
    problems: list[dict[str, str]] = []
    registered: dict[str, int] = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            problems.append(_facts_problem("drawings/REGISTRY.json", f"注册条目不是对象：{entry!r}"))
            continue
        drawing_id, revision = entry.get("drawing_id"), entry.get("revision")
        if not isinstance(drawing_id, str) or not drawing_id or not isinstance(revision, int) or isinstance(revision, bool):
            problems.append(_facts_problem("drawings/REGISTRY.json", f"注册条目形状坏（drawing_id/revision）：{entry!r}"))
            continue
        if revision > registered.get(drawing_id, -1):
            registered[drawing_id] = revision
    try:
        events = Ledger(Path(root)).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        problems.append(_facts_problem("ledger/", f"账本读不了（{type(exc).__name__}: {exc}）：图纸最新版本无法与 drawing.validated 核对，影响面不可信"))
        events = []
    validated: dict[str, int] = {}
    for event in events:
        if event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        drawing_id, revision = payload.get("drawing_id"), payload.get("revision")
        if isinstance(drawing_id, str) and drawing_id and isinstance(revision, int) and not isinstance(revision, bool) and revision > validated.get(drawing_id, -1):
            validated[drawing_id] = revision
    for drawing_id, revision in sorted(validated.items()):
        projected = registered.get(drawing_id)
        if projected is None:
            problems.append(_facts_problem("drawings/REGISTRY.json", f"账本有 {drawing_id} rev{revision} 的 drawing.validated，但注册表没有它的任何已注册版本：影响面会被缩小"))
        elif projected != revision:
            problems.append(_facts_problem("drawings/REGISTRY.json", f"{drawing_id} 账本最新是 rev{revision}，注册投影最新却是 rev{projected}：注册投影落后/不一致，影响面会被旧版掩盖"))
    blocks: list[dict[str, Any]] = []
    for drawing_id, revision in sorted(registered.items()):
        label = f"drawings/{drawing_id}.rev{revision}.json"
        data = _read_json(Path(root) / label)
        if data is None:
            problems.append(_facts_problem(label, f"已注册图纸 {drawing_id} rev{revision} 的快照读不了/不是对象：影响面不能漏算，候选集也不能缺项"))
            continue
        blocks.append(data)
    return blocks, problems

# 证据解析（委托 review_rubric 的唯一实现）

def evidence_refs(items: Any) -> dict[str, list[str]]:
    """把 finding 的 ``evidence`` 解析成锚点/REQ/AC/task 引用（委托 review_rubric）。"""
    return review_rubric.parse_evidence(items)

evidence_problems = review_rubric.evidence_problems

def _candidate_reqs(candidates: Iterable[Any]) -> list[str]:
    result: set[str] = set()
    for item in candidates or ():
        value = item.get("req") if isinstance(item, Mapping) else item
        if isinstance(value, str) and review_rubric.is_req_id(value):
            result.add(value.strip())
    return sorted(result)

# PRD：baseline 候选集、delta 档位与影响面

def _prd_reqdiscuss_omissions(
    root: str | Path, machine: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    existing = {
        item.get("req_id") for item in machine.get("requirements") or []
        if isinstance(item, Mapping) and isinstance(item.get("req_id"), str)
    }
    candidates: list[dict[str, Any]] = []
    problems: list[dict[str, str]] = []
    for path in sorted((Path(root) / "reqdiscuss").glob("*/coverage.json")):
        data = _read_json(path)
        if data is None:
            problems.append(_facts_problem(path.relative_to(Path(root)).as_posix(), "锚点判定文件读不了：覆盖判定不可核，候选集缺项"))
            continue
        anchors = data.get("anchors")
        if not isinstance(anchors, Mapping):
            problems.append(_facts_problem(path.relative_to(Path(root)).as_posix(), "锚点判定文件缺 anchors 对象：候选集不可核"))
            continue
        for anchor, entry in sorted(anchors.items()):
            if not isinstance(entry, Mapping) or entry.get("verdict") != "prd":
                continue
            target = entry.get("target")
            if not isinstance(target, str) or not review_rubric.is_req_id(target) or target in existing:
                continue
            candidates.append({"kind": "prd_anchor_without_req", "anchor": anchor, "req": target, "detail": f"锚点判为 prd ⇒ {target}，但注册 PRD 里没有这条 REQ"})
    return candidates, problems

def prd_omission_candidates(root: str | Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """机器候选集 + 读取缺口：锚点判 prd 但注册 PRD 里没有对应 REQ。"""
    pin = _plan_pin(_plan(root), "prd")
    if pin is None:
        return [], [_facts_problem(str(PLAN_PATH), "计划缺 prd pin：读不到已注册 PRD，候选集算不出（不能按没有遗漏放行）")]
    machine = _prd_machine(root, *pin)
    if machine is None:
        return [], [_facts_problem(f"prd/{pin[0]}.rev{pin[1]}.json", f"已注册 PRD {pin[0]} rev{pin[1]} 读不到：候选集算不出")]
    return _prd_reqdiscuss_omissions(root, machine)

def prd_baseline(
    root: str | Path, report: Any, omissions: Iterable[Any] | None = None,
) -> dict[str, Any]:
    """PRD baseline 的 service 入口：候选集从机器事实算，六问判定在 rubric。"""
    problems: list[dict[str, str]] = []
    if omissions is None:
        candidates, problems = prd_omission_candidates(root)
    else:
        candidates = list(omissions)
    result = review_rubric.prd_baseline(report, candidates)
    result["payload"]["machine_candidates"] = candidates
    return _merge_problems(result, problems)

def prd_delta_level(root: str | Path, artifact: str) -> str:
    """机器档位：PRD delta 的五档（从账本 stage 折出来；无架构返回 ``""``）。"""
    stage = review_model.stage(root, "prd", artifact)
    return review_rubric.delta_level(stage)

def _artifact_path(report: Any) -> str:
    value = report.get("input") if isinstance(report, Mapping) else None
    artifact = value.get("artifact") if isinstance(value, Mapping) else None
    path = artifact.get("path") if isinstance(artifact, Mapping) else None
    return path if isinstance(path, str) else ""

def prd_delta_impact(
    root: str | Path, changed_reqs: Iterable[str], removed_reqs: Iterable[str],
    level: str,
) -> dict[str, Any]:
    """delta 影响面：从注册事实算图纸 / 里程碑 / ARCH 组件与已实现代码。"""
    targets = {
        item for item in (*changed_reqs, *removed_reqs)
        if isinstance(item, str) and item
    }
    problems: list[dict[str, str]] = []
    drawing_for_req: dict[str, list[str]] = {}
    blocks, drawing_problems = _latest_drawings(root)
    problems.extend(drawing_problems)
    for block in blocks:
        drawing_id = block.get("drawing_id")
        scope = block.get("scope")
        refs = scope.get("req_refs") if isinstance(scope, Mapping) else None
        if not isinstance(drawing_id, str) or not isinstance(refs, list):
            problems.append(_facts_problem("drawings/", f"图纸快照缺 drawing_id 或 scope.req_refs：{block!r} 的影响面不可核"))
            continue
        for req in sorted(targets & {item for item in refs if isinstance(item, str)}):
            drawing_for_req.setdefault(req, []).append(drawing_id)
    drawings = sorted({item for values in drawing_for_req.values() for item in values})
    plan = _plan(root)
    if not plan:
        problems.append(_facts_problem(str(PLAN_PATH), "计划读不了：里程碑影响面与 ARCH pin 算不出"))
    else:
        for key in ("prd", "arch"):
            if _plan_pin(plan, key) is None:
                problems.append(_facts_problem(str(PLAN_PATH), f"计划缺 {key} pin（或形状坏）：下游影响面不完整，不能按无影响判"))
        if not isinstance(plan.get("milestones"), list):
            problems.append(_facts_problem(str(PLAN_PATH), "计划缺 milestones 数组：里程碑影响面不可核"))
    mapping = plan.get("requirement_milestone")
    if plan and not isinstance(mapping, Mapping):
        problems.append(_facts_problem(str(PLAN_PATH), "计划缺 requirement_milestone 对象：里程碑影响面算不出"))
        mapping = {}
    milestones = sorted({
        value for req in targets
        for value in [mapping.get(req) if isinstance(mapping, Mapping) else None]
        if isinstance(value, str)
    })
    components: list[str] = []
    pin = _plan_pin(plan, "arch")
    if pin is not None:
        block = _arch_block(root, *pin)
        if block is None:
            problems.append(_facts_problem(f"arch/{pin[0]}.rev{pin[1]}.md", f"已注册 ARCH {pin[0]} rev{pin[1]} 读不到：组件影响面算不出"))
            block = {}
        for component in block.get("components") or []:
            if not isinstance(component, Mapping):
                continue
            refs = component.get("req_refs")
            if isinstance(refs, list) and targets & {item for item in refs if isinstance(item, str)}:
                identifier = component.get("id")
                if isinstance(identifier, str):
                    components.append(identifier)
    return {
        "arch": sorted(set(components)),
        "milestones": milestones,
        "drawings": drawings,
        "implemented_code": bool(drawings) and level == "已完工",
        "drawing_for_req": {
            req: sorted(set(ids)) for req, ids in sorted(drawing_for_req.items())
        },
        "problems": problems,
    }

def check_prd_delta(
    root: str | Path, report: Any, artifact: str | None = None,
) -> dict[str, Any]:
    """PRD delta 的 service 入口：档位读账本、影响面读注册事实，判定在 rubric。"""
    artifact = artifact if artifact is not None else _artifact_path(report)
    try:
        level = prd_delta_level(root, artifact)
    except review_model.AxisError as exc:
        return _rubric_result([review_rubric.finding(
            "E_RUBRIC_FACTS_UNREADABLE", "/ledger",
            f"账本/注册表读不了（{exc.code}: {exc.detail}）：算不出档位，"
            "delta 不得放行",
        )])
    delta = report.get("rubric") if isinstance(report, Mapping) else None
    delta = delta.get("delta") if isinstance(delta, Mapping) else None
    diff = delta.get("diff") if isinstance(delta, Mapping) else None
    added, removed, changed = review_rubric.diff_requirements(diff)
    impact = prd_delta_impact(root, changed, removed, level)
    problems = [
        item for item in impact.get("problems") or [] if isinstance(item, Mapping)
    ]
    impact = {key: value for key, value in impact.items() if key != "problems"}
    result = review_rubric.prd_delta(report, level=level, impact=impact)
    result = _merge_problems(result, problems)
    result["payload"].update({"impact": impact, "diff_added": added})
    return result

def _rubric_result(findings: list[dict[str, str]]) -> dict[str, Any]:
    blocking = [item for item in findings if item["severity"] == "block"]
    return {
        "ok": not blocking,
        "code": blocking[0]["code"] if blocking else "",
        "findings": findings,
        "payload": {},
    }

def _merge_problems(
    result: Mapping[str, Any], problems: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """把机器事实的读取缺口并进题面结果：**保留原 payload**，错误码排最前。"""
    extra = [dict(item) for item in problems if isinstance(item, Mapping)]
    if not extra:
        return dict(result)
    merged = extra + list(result.get("findings") or [])
    blocking = [item for item in merged if item["severity"] == "block"]
    return {
        "ok": not blocking,
        "code": blocking[0]["code"] if blocking else "",
        "findings": merged,
        "payload": dict(result.get("payload") or {}),
    }

# ARCH：四类遗漏候选（机器先算）

def _entry_module(invoke: Any) -> str | None:
    """入口 ``invoke`` 里的 ``codist.<module>`` 模块名；不是这种命令返回 ``None``。"""
    if not isinstance(invoke, str):
        return None
    tokens = invoke.split()
    if len(tokens) < 3 or tokens[0] != "{python}" or tokens[1] != "-m":
        return None
    module = tokens[2]
    if not module.startswith("codist."):
        return None
    return module.rsplit(".", 1)[-1]

def _produced(block: Mapping[str, Any], module: str) -> bool:
    """图纸里是否有任务声明生产 ``src/codist/<module>.py``（入口生产者）。"""
    target = f"src/codist/{module}.py"
    for task in block.get("tasks") or []:
        if not isinstance(task, Mapping):
            continue
        declarations = task.get("declarations")
        created = declarations.get("created") if isinstance(declarations, Mapping) else None
        for item in created or []:
            if isinstance(item, Mapping):
                path = item.get("path")
                if isinstance(path, str) and path.replace("\\", "/") == target:
                    return True
        for item in task.get("deliverables") or []:
            if isinstance(item, Mapping):
                name = item.get("name")
                if isinstance(name, str) and name.replace("\\", "/") == target:
                    return True
    return False

def arch_omission_candidates(prd_block: Any, arch_block: Any, drawings: Iterable[Any] = ()) -> list[dict[str, Any]]:
    """ARCH 的四类遗漏候选：REQ 无组件 / 组件无层 / 技术项缺决定 / 入口无生产者。"""
    candidates: list[dict[str, Any]] = []
    prd_block = prd_block if isinstance(prd_block, Mapping) else {}
    arch_block = arch_block if isinstance(arch_block, Mapping) else {}
    req_ids = sorted({item.get("req_id") for item in prd_block.get("requirements") or [] if isinstance(item, Mapping) and isinstance(item.get("req_id"), str)})
    components = [item for item in arch_block.get("components") or [] if isinstance(item, Mapping)]
    covered = {req for c in components for req in (c.get("req_refs") or []) if isinstance(req, str)}
    candidates.extend({"kind": "req_without_component", "subject": req, "detail": f"{req} 没有被任何 ARCH 组件承载"} for req in req_ids if req not in covered)
    served = {m.get("component") for m in arch_block.get("modules") or [] if isinstance(m, Mapping)}
    for component in components:
        if isinstance(identifier := component.get("id"), str) and identifier not in served:
            candidates.append({"kind": "component_without_layer", "subject": identifier, "detail": f"组件 {identifier} 没有任何模块落层（无层归属）"})
    for item in arch_block.get("technology") or []:
        if not isinstance(item, Mapping) or item.get("na") is True:
            continue
        point, decision = item.get("point"), item.get("decision")
        if isinstance(point, str) and (not isinstance(decision, str) or not decision.strip()):
            candidates.append({"kind": "tech_without_decision", "subject": point, "detail": f"技术项 {point} 既没有 decision 也没有 na:true"})
    for block in drawings or ():
        if not isinstance(block, Mapping):
            continue
        drawing_id, architecture = block.get("drawing_id"), block.get("architecture")
        entrypoints = architecture.get("entrypoints") if isinstance(architecture, Mapping) else None
        for entry in entrypoints or []:
            if not isinstance(entry, Mapping) or entry.get("kind") not in (None, "cli"):
                continue
            module = _entry_module(entry.get("invoke"))
            if module is None or _produced(block, module):
                continue
            identifier = entry.get("id") if isinstance(entry.get("id"), str) else "?"
            candidates.append({"kind": "entrypoint_without_producer", "subject": f"{identifier}@{drawing_id}", "detail": f"入口 {identifier} 的模块 codist.{module} 没有任务生产"})
    return sorted(candidates, key=lambda item: (item["kind"], item["subject"]))

def arch_candidates(root: str | Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """从注册事实算 ARCH 候选集；读不到事实时返回读取缺口（fail-closed）。"""
    plan = _plan(root)
    prd_pin, arch_pin = _plan_pin(plan, "prd"), _plan_pin(plan, "arch")
    if prd_pin is None or arch_pin is None:
        return [], [review_rubric.finding("E_RUBRIC_FACTS_UNREADABLE", str(PLAN_PATH), "计划缺 prd/arch pin：算不出 ARCH 遗漏候选，不得凭模型编造")]
    prd_block, arch_block = _prd_machine(root, *prd_pin), _arch_block(root, *arch_pin)
    if prd_block is None or arch_block is None:
        return [], [review_rubric.finding("E_RUBRIC_FACTS_UNREADABLE", "arch/", f"已注册 PRD {prd_pin[0]} rev{prd_pin[1]} 或 ARCH {arch_pin[0]} rev{arch_pin[1]} 读不到：候选集无法计算")]
    drawings, drawing_problems = _latest_drawings(root)
    return ([], drawing_problems) if drawing_problems else (arch_omission_candidates(prd_block, arch_block, drawings), [])

_arch_history = cache(lambda: _read_json(Path(__file__).resolve().parents[2] / "tests/fixtures/arch-history-45.json"))

def check_arch_review(root: str | Path, report: Any, *, report_source: tuple[str, str] | None = None) -> dict[str, Any]:
    """ARCH 评审的 service 入口：候选集机器先算，双线/判级/fundamental 在 rubric。"""
    if report_source is not None and (replay := review_rubric.replay_arch_history(report, report_source, _arch_history())) is not None:
        return replay
    candidates, problems = arch_candidates(root)
    result = review_rubric.arch_review(report, candidates)
    result["payload"]["machine_candidates"] = candidates
    return _merge_problems(result, problems)

# 里程碑：to_state 可证性（只读评估，不跑 codist.closure check）

def milestone_to_state(plan: Mapping[str, Any], prd: Any, drawings: Iterable[Any], milestone: str | None = None, deferred: Any = None) -> dict[str, Any]:
    """``to_state`` 可证性：用 :func:`codist.closure_model.l0_closure` 只读算 gap。"""
    value = milestone if isinstance(milestone, str) and milestone else plan.get("milestone")
    mapping = plan.get("requirement_milestone")
    if not isinstance(value, str) or not value:
        return {"provable": False, "milestone": value, "problems": [], "gaps": [{"gap": True, "detail": "计划里没有 milestone：to_state 无从证明"}], "blocking": [{"gap": True, "detail": "计划里没有 milestone"}]}
    if not isinstance(mapping, Mapping):
        return {"provable": False, "milestone": value, "problems": [], "gaps": [{"gap": True, "detail": "计划缺 requirement_milestone"}], "blocking": [{"gap": True, "detail": "计划缺 requirement_milestone"}]}
    try:
        gaps = closure_model.l0_closure({"milestone": value, "requirement_milestone": mapping}, prd if isinstance(prd, Mapping) else {}, [item for item in drawings or () if isinstance(item, Mapping)], deferred if isinstance(deferred, Mapping) else {})
    except (ValueError, TypeError) as exc:
        return {"provable": False, "milestone": value, "problems": [], "gaps": [{"gap": True, "detail": f"覆盖评估失败：{exc}"}], "blocking": [{"gap": True, "detail": f"覆盖评估失败：{exc}"}]}
    blocking = [item for item in gaps if item.get("gap")]
    return {"provable": not blocking, "milestone": value, "gaps": gaps, "blocking": blocking, "problems": []}

def _unprovable(problems: Iterable[Mapping[str, Any]], milestone: str | None) -> dict[str, Any]:
    items = [dict(item) for item in problems if isinstance(item, Mapping)]
    gaps = [{"gap": True, "detail": str(item.get("message", ""))} for item in items]
    return {"provable": False, "milestone": milestone, "gaps": gaps, "blocking": gaps, "problems": items}

def milestone_to_state_from_root(root: str | Path, milestone: str | None = None) -> dict[str, Any]:
    """从注册事实（计划 + 已注册 PRD 快照 + 已注册图纸快照）算 to_state 可证性。"""
    plan = _plan(root)
    if not plan:
        return _unprovable([_facts_problem(str(PLAN_PATH), "计划读不了：to_state 无从证明")], milestone)
    pin = _plan_pin(plan, "prd")
    if pin is None:
        return _unprovable([_facts_problem(str(PLAN_PATH), "计划缺 prd pin：读不到已注册 PRD")], milestone)
    if not isinstance(plan.get("requirement_milestone"), Mapping):
        return _unprovable([_facts_problem(str(PLAN_PATH), "计划缺 requirement_milestone 对象：覆盖评估算不出")], milestone)
    prd_block = _prd_machine(root, *pin)
    if prd_block is None:
        return _unprovable([_facts_problem(f"prd/{pin[0]}.rev{pin[1]}.json", f"已注册 PRD {pin[0]} rev{pin[1]} 读不到")], milestone)
    drawings, problems = _latest_drawings(root)
    return _unprovable(problems, milestone) if problems else milestone_to_state(plan, prd_block, drawings, milestone)

# 图纸：scope 的 AC 与四问接线

def drawing_ac_refs(drawing_block: Any) -> list[str]:
    """图纸 ``scope.ac_refs``（评审必须逐条覆盖的 AC 集合）。"""
    scope = drawing_block.get("scope") if isinstance(drawing_block, Mapping) else None
    refs = scope.get("ac_refs") if isinstance(scope, Mapping) else None
    return sorted({item for item in refs or [] if isinstance(item, str)})

def check_drawing_review(
    report: Any, drawing_block: Any = None, *,
    arch: Any = None, sandbox: bool = False,
) -> dict[str, Any]:
    """图纸四问的 service 入口：AC 集合从图纸 scope 读，判定在 rubric。"""
    return review_rubric.drawing_four(
        report, drawing_block, ac_refs=drawing_ac_refs(drawing_block),
        sandbox=sandbox, arch=arch,
    )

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

def _report_entries(report: Any) -> list[dict[str, Any]]:
    if not isinstance(report, Mapping):
        return []
    return [v for k in ("findings", "issues") for item in (report.get(k) if isinstance(report.get(k), list) else ()) if (v := _entry_view(item)) is not None]

def _table_entries(root: Path) -> list[dict[str, Any]]:
    return [v for row in review_debt.p2_rows(root) if (v := _entry_view(row)) is not None]

def _open(entry: Mapping[str, Any], *, now: str | None = None) -> bool:
    return not review_debt.cleared(entry, now=now)

def _blocking(entries: Iterable[Mapping[str, Any]], gate: str, *, now: str | None = None) -> list[dict[str, Any]]:
    return [dict(e) for e in entries if _open(e, now=now) and review_debt.gate_effects(str(e["severity"]))[gate]]

def _ids(entries: Iterable[Mapping[str, Any]]) -> str:
    return "、".join(str(e.get("id") or e.get("path") or e.get("code") or "?") for e in entries)

def _gate_result(name: str) -> dict[str, Any]:
    return {"gate": name, "verdict": "pass", "findings": [], "blocking": [], "debt": []}

def _debt_rows(entries: Iterable[Mapping[str, Any]], *, owner: str, due: str, artifact: str, now: str | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for entry in entries:
        if not _open(entry, now=now):
            continue
        try:
            rows.append(review_debt.debt_row_from_finding(dict(entry), owner=owner, due=due, artifact=artifact))
        except ValueError:
            continue
    return rows

def gates(
    root: str | Path, *, report: Any = None, report_source: tuple[str, str] | None = None,
    findings: Any = None, conclusion: str | None = None, artifact: Any = None,
    required_pins: Any = None, pin_only: bool = False, owner: str = "supervisor", due: str = "", now: str | None = None,
) -> dict[str, Any]:
    """唯一门判定：读同一张 P0–P3 表，产出注册 / 派工 / 收口三处结论（纯读）。"""
    root_path = Path(root)
    entries: list[dict[str, Any]] = []
    legacy = isinstance(report, Mapping) and report.get("schema") in review_schema.LEGACY_SCHEMAS
    if isinstance(report, Mapping):
        entries.extend(_report_entries(report))
        if conclusion is None:
            value = report.get("conclusion")
            conclusion = value if isinstance(value, str) else None
    for item in findings if isinstance(findings, (list, tuple)) else []:
        view = _entry_view(item)
        if view is not None:
            entries.append(view)
    table_entries = _table_entries(root_path)
    combined = entries + table_entries
    table_state = review_debt.p2_state(root_path)
    table_problems: list[dict[str, str]] = []
    if table_state["state"] == "malformed":
        table_problems.append(_gate_finding("E_REVIEW_DEBT_SHAPE", "/items", f"{review_debt.P2_PATH.as_posix()} 存在但形状不成立：读不出来不能当成“没有债务”"))
    elif table_state["present"]:
        table_problems.extend(review_debt.validate_p2(review_debt.p2_document(root_path)))

    # ---------------- 注册门 ----------------
    registration = _gate_result("registration")
    registration["findings"].extend(review_rubric.arch_guard_problems(report, None, None, artifact))
    pin_coverage = False
    if isinstance(report, Mapping) and isinstance(artifact, Mapping) and not legacy:
        if problems := _artifact_mismatch(report, artifact):
            registration["findings"].extend(problems)
        pin_coverage = _check_claimed_binding(root_path, report, artifact, registration["findings"], required_pins=required_pins, pin_only=pin_only)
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
    if blocking:
        registration["blocking"] = blocking
        registration["findings"].append(_gate_finding("E_MILESTONE_NOT_READY", "/findings", "有未清 P0/P1（" + _ids(blocking) + "）：注册门拒绝；P0/P1 未清不得注册，只能登记为债"))
    registration["debt"] = _debt_rows(combined, owner=owner, due=due, artifact=str(artifact.get("label") or "") if isinstance(artifact, Mapping) else "", now=now)
    binding = binding_report(root_path, artifact, owner=owner, due=due or "2026-12-31")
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
        dispatch["findings"].append(_gate_finding("E_MILESTONE_NOT_READY", "/findings", "有未清 P0/P1（" + _ids(open_p0p1) + "）：派工门拒绝；P2 才不挡派工"))
    dispatch["findings"].extend(table_problems)
    dispatch["verdict"] = "fail" if dispatch["findings"] else "pass"
    dispatch["table"] = table_state

    # ---------------- 收口门 ----------------
    closure = _gate_result("closure")
    closure["findings"].extend(table_problems)
    closure["findings"].extend(review_debt.closure_gate(root_path, now=now))
    closure["findings"].extend(review_debt.legacy_debt_problems(root_path))
    closure["findings"].extend(review_store.split_decision_problems(root_path))
    closure["blocking"] = _blocking(table_entries, "closure", now=now)
    closure["verdict"] = "fail" if closure["findings"] else "pass"
    closure["table"] = table_state

    return {
        "schema": GATES_SCHEMA, "table": table_state, "gate_table": review_debt.gate_table(),
        "registration": registration, "dispatch": dispatch, "closure": closure, "binding": binding,
    }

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
                if (problem := _explicit_pin_problem(pin)) is not None:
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

def binding_report(root: str | Path, artifact: Any, *, owner: str = "supervisor", due: str = "2026-12-31") -> dict[str, Any]:
    """读里程碑制品绑定降级面；尚未确认的前置态跳过，已注册版本原样复核。"""
    if not isinstance(artifact, Mapping):
        return {"degraded": [], "debt": []}
    if artifact.get("kind") != "milestones":
        return {"ok": True, "code": "", "message": "", "input": None, "degraded": [], "debt": []}
    revision = artifact.get("rev")
    if not isinstance(revision, int):
        return {"degraded": [], "debt": []}
    artifact_id = str(artifact.get("id") or "PLAN")
    if not _has_plan_confirmation(root, revision):
        return {"ok": True, "code": "", "message": "", "input": None, "degraded": [], "debt": []}
    return review_store.binding(root, "milestones", artifact_id, revision, owner=owner, due=due)

def _has_plan_confirmation(root: str | Path, revision: int) -> bool:
    """账本里是否已有该 ``rev`` 的 ``milestones.confirmed``；读不了按有处理（fail-closed）。"""
    try:
        events = Ledger(Path(root)).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError):
        return True
    return any(
        event.get("type") == "milestones.confirmed"
        and isinstance(event.get("object"), Mapping)
        and event["object"].get("rev") == revision
        for event in events
    )


def _parse_doc_block(kind: str, rel_path: str, text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    if rel_path.endswith(".json"):
        try: data = json.loads(text)
        except ValueError as exc: return None, [_finding("E_TYPE_MISMATCH", "/artifact", f"JSON 候选不可解析: {exc}")]
        if not isinstance(data, dict): return None, [_finding("E_TYPE_MISMATCH", "/artifact", "候选 JSON 顶层必须是对象")]
        return next((data[k] for k in ("machine", "block") if isinstance(data.get(k), dict)), data), []
    parsers = {"prd": prd_parse.parse_document, "arch": arch_schema.parse, "drawing": drawing_parse.parse_document, "milestones": milestones.parse_document}
    block, probs = parsers[kind](text)
    return (block if isinstance(block, dict) else None), [dict(p) for p in (probs or ())]

def _doc_scope_pins(root: Path, kind: str, block: Mapping[str, Any], prev_block: Mapping[str, Any] | None, findings: list[dict[str, str]], *, declared_pins: Any = None) -> tuple[dict[str, list[str]], list[dict[str, Any]]]:
    if kind == "prd":
        reqs = sorted({r["req_id"] for r in (block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)})
        acs = sorted({a["ac_id"] for a in (block.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)})
        return {"anchors": [], "req_refs": reqs, "ac_refs": acs, "tasks": []}, []
    if kind == "milestones": return milestones._review_scope(dict(block)), milestones._upstream_pins(dict(block))
    if kind == "arch":
        pinned = block.get("prd")
        pins = [{"kind": "prd", "id": pinned.get("id"), "rev": pinned.get("rev"), "hash": pinned.get("hash")}] if isinstance(pinned, Mapping) else []
        creqs = lambda b: {r for c in (b.get("components") or ()) if isinstance(c, Mapping) for r in (c.get("req_refs") or ()) if isinstance(r, str)}
        refs = creqs(block)
        if isinstance(prev_block, Mapping):
            refs ^= creqs(prev_block)
            if any(canonical_bytes(block.get(f)) != canonical_bytes(prev_block.get(f)) for f in ("layers", "modules")):
                prd_b = _prd_machine(root, pins[0]["id"], pins[0]["rev"]) if pins and isinstance(pins[0].get("id"), str) and isinstance(pins[0].get("rev"), int) else None
                if any(isinstance(r, Mapping) and r.get("req_id") == "REQ-94" for r in ((prd_b or {}).get("requirements") or ())): refs.add("REQ-94")
        return {"anchors": [], "req_refs": sorted(refs), "ac_refs": [], "tasks": []}, pins
    tasks = [t for t in (block.get("tasks") or ()) if isinstance(t, Mapping)]
    if isinstance(top_prd := block.get("prd"), Mapping):
        for pos, t in enumerate(tasks):
            tprd = t.get("traces", {}).get("prd") if isinstance(t.get("traces"), Mapping) else None
            if not isinstance(tprd, Mapping) or dict(tprd) != dict(top_prd):
                findings.append(_finding("E_REVIEW_RECORD_STALE", f"/tasks/{pos}/traces/prd", "任务 traces.prd 与顶层 prd 不一致"))
    scope = {
        "anchors": [], "tasks": sorted({t["task_id"] for t in tasks if isinstance(t.get("task_id"), str)}),
        "req_refs": sorted({r for t in tasks if isinstance(t.get("traces"), Mapping) for r in (t["traces"].get("req_refs") or ()) if isinstance(r, str)}),
        "ac_refs": sorted({a for t in tasks if isinstance(t.get("traces"), Mapping) for a in (t["traces"].get("ac_refs") or ()) if isinstance(a, str)}),
    }
    pins: list[dict[str, Any]] = []
    if isinstance(prd := block.get("prd"), Mapping): pins.append({"kind": "prd", "id": prd.get("id"), "rev": prd.get("rev"), "hash": prd.get("hash")})
    arch = (block.get("architecture") or {}).get("arch") if isinstance(block.get("architecture"), Mapping) else None
    if isinstance(arch, Mapping): pins.append({"kind": "arch", "id": arch.get("arch_id", arch.get("id")), "rev": arch.get("revision", arch.get("rev")), "hash": arch.get("hash")})
    targets, xok = slice_digest.drawing_cross_refs(block)
    if not xok: findings.append(_finding("E_FIELD_MISSING", "/input/pins", "图纸跨图依赖字段缺失、形状非法或目标版本冲突：必需上游 pin 不可核"))
    else: pins.extend(_resolve_cross_drawing_pins(root, targets, declared_pins, findings))
    return scope, pins

def _item_digests(kind: str, block: Mapping[str, Any] | None) -> dict[tuple[str, str], str]:
    if not isinstance(block, Mapping): return {}
    digests: dict[tuple[str, str], str] = {}
    if kind == "prd":
        for r in block.get("requirements") or ():
            if isinstance(r, Mapping) and isinstance(rid := r.get("req_id"), str) and (d := slice_digest.req_slice_digest(block, [rid])): digests[("req_refs", rid)] = d
        for a in block.get("acceptance") or ():
            if isinstance(a, Mapping) and isinstance(aid := a.get("ac_id"), str) and (d := slice_digest.req_slice_digest(block, (), [aid])): digests[("ac_refs", aid)] = d
    elif kind == "arch":
        comps = [c for c in (block.get("components") or ()) if isinstance(c, Mapping)]
        mods = [m for m in (block.get("modules") or ()) if isinstance(m, Mapping)]
        for r in {req for c in comps for req in (c.get("req_refs") or ()) if isinstance(req, str)}:
            rel_c = [c for c in comps if r in (c.get("req_refs") or ())]
            cids = {c.get("id") for c in rel_c}; rel_m = [m for m in mods if m.get("component") in cids]; mids = {m.get("id") for m in rel_m}
            rel_a = [a for a in (block.get("adrs") or ()) if isinstance(a, Mapping) and (r in (a.get("req_refs") or ()) or bool(set(a.get("components") or ()) & cids) or bool(set(a.get("modules") or ()) & mids))]
            digests[("req_refs", r)] = sha256_hex(canonical_bytes({"components": rel_c, "modules": rel_m, "layers": block.get("layers") or [], "adrs": rel_a}))
    elif kind == "milestones":
        by_mid: dict[str, list[str]] = {}
        if isinstance(rmap := block.get("requirement_milestone"), Mapping):
            for req, mid in rmap.items():
                if isinstance(req, str) and isinstance(mid, str): by_mid.setdefault(mid, []).append(req)
        for m in block.get("milestones") or ():
            if isinstance(m, Mapping) and isinstance(mid := m.get("id"), str):
                reqs = sorted(by_mid[mid] if mid in by_mid else (r for r in (m.get("req_refs") or ()) if isinstance(r, str)))
                dig = sha256_hex(canonical_bytes({"id": mid, "scope": m.get("scope", m.get("title", "")), "after": list(m.get("after") or ()), "from_state": m.get("from_state", ""), "to_state": m.get("to_state", ""), "req_refs": reqs}))
                for r in reqs: digests[("req_refs", r)] = dig
    elif kind == "drawing":
        biz = lambda t: {**t, "traces": {k: v for k, v in t["traces"].items() if k != "prd"}} if isinstance(t.get("traces"), Mapping) else dict(t)
        tasks = [t for t in (block.get("tasks") or ()) if isinstance(t, Mapping)]
        for t in tasks:
            if isinstance(tid := t.get("task_id"), str): digests[("tasks", tid)] = sha256_hex(canonical_bytes(biz(t)))
        for fld in ("req_refs", "ac_refs"):
            for item in {x for t in tasks if isinstance(t.get("traces"), Mapping) for x in (t["traces"].get(fld) or ()) if isinstance(x, str)}:
                digests[(fld, item)] = sha256_hex(canonical_bytes([biz(t) for t in tasks if isinstance(t.get("traces"), Mapping) and item in (t["traces"].get(fld) or ())]))
    return digests

def _verified_pin_map(root: Path, raw_pins: Any, required_pins: Sequence[Mapping[str, Any]] | None, findings: list[dict[str, str]], path: str) -> dict[tuple[str, str], dict[str, Any]] | None:
    if not isinstance(raw_pins, list): findings.append(_finding("E_REVIEW_RECORD_STALE", path, "pins 必须是数组")); return None
    before, by_key = len(findings), {}
    for pin in raw_pins:
        if (prob := _explicit_pin_problem(pin)) is not None: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"pin 形状非法: {prob}")); continue
        key = (pin["kind"], pin["id"])
        if key in by_key: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"重复 pin: {key}")); continue
        try: reg_hash = review_store.registered_content_hash(root, pin["kind"], pin["id"], pin["rev"])
        except review_store.StoreError as exc: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"pin {pin['id']} rev{pin['rev']} 不可核: {exc.detail}")); continue
        if reg_hash != pin["hash"]: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"pin {pin['id']} rev{pin['rev']} hash 与已注册快照不符")); continue
        by_key[key] = dict(pin)
    if required_pins is not None:
        req_keys: set[tuple[str, str]] = set()
        for rpin in required_pins:
            if (prob := _explicit_pin_problem(rpin)) is not None: findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"必需 pin 形状非法: {prob}")); continue
            rkey = (rpin["kind"], rpin["id"]); req_keys.add(rkey)
            if by_key.get(rkey) != dict(rpin): findings.append(_finding("E_REVIEW_RECORD_STALE", path, f"缺少或不匹配必需 pin {rpin['id']} rev{rpin['rev']}"))
        if set(by_key) != req_keys: findings.append(_finding("E_REVIEW_RECORD_STALE", path, "pins 含未声明的多余上游条目"))
    return by_key if len(findings) == before else None

def _read_checked_json(reader: Callable[[str], bytes], path: Any, sha: Any, size: Any, schema: str | None) -> tuple[dict[str, Any] | None, bytes | None, str]:
    if not isinstance(path, str) or not path.strip(): return None, None, "路径缺失"
    try: raw = reader(path); obj = json.loads(raw.decode("utf-8"))
    except (OSError, KeyError, UnicodeError, ValueError) as exc: return None, None, f"读/解析 {path} 失败: {exc}"
    if sha256_hex(raw) != sha or len(raw) != size or not isinstance(obj, dict) or (schema and obj.get("schema") != schema):
        return None, None, f"{path} 哈希、长度或 schema 不匹配"
    return obj, raw, ""

def _check_content_shards(c_shards: Any, bytes_len: Any, raw: bytes | None) -> str:
    is_int = lambda v: isinstance(v, int) and not isinstance(v, bool)
    if not isinstance(c_shards, list) or (bytes_len and not c_shards): return "缺少正文分片清单"
    if raw is not None and len(raw) != bytes_len: return f"正文快照长度 {len(raw)} != {bytes_len}"
    cursor = 0
    for idx, cs in enumerate(c_shards, 1):
        bad = (not isinstance(cs, Mapping) or not is_int(cs.get("index")) or cs["index"] != idx or not is_int(cs.get("total")) or cs["total"] != len(c_shards)
               or not is_int(cs.get("start_byte")) or cs["start_byte"] != cursor or not is_int(cs.get("end_byte"))
               or cs["end_byte"] < cursor or not doc_review.is_hex64(cs.get("sha256")))
        if bad: return f"正文分片 {idx} 不连续、类型非法或残缺"
        if raw is not None and sha256_hex(raw[cursor : cs["end_byte"]]) != cs["sha256"]: return f"正文分片 {idx} SHA-256 与快照字节不匹配"
        cursor = cs["end_byte"]
    return "" if cursor == bytes_len else f"正文分片总字节 {cursor} != {bytes_len}"

def _verify_shard_executions(
    report: Mapping[str, Any], ref: Mapping[str, Any], receipt: Mapping[str, Any], expected_sha: Any,
    reader: Callable[[str], bytes], expected_buckets: Mapping[int, set[str]], expected_prompts: Mapping[int, str],
    findings: list[dict[str, str]], *, trusted_exec_sha256: str | None = None, author_channel: Mapping[str, Any] | None = None,
) -> tuple[dict[int, str], dict[int, dict[str, dict[str, Any]]], list[dict[str, Any]], dict[str, Any], list[str]]:
    exits, c_shards, ans_shas, ans_items = receipt.get("exits"), receipt.get("content_shards"), {}, {}
    raw_findings: list[dict[str, Any]] = []
    merged_rubric: dict[str, Any] = {}
    conflicts: list[str] = []
    is_int = lambda v: isinstance(v, int) and not isinstance(v, bool)
    if not isinstance(c_shards, list): return ans_shas, ans_items, raw_findings, merged_rubric, conflicts
    expected_idx = set(range(1, len(c_shards) + 1))
    if not isinstance(exits, list):
        _stale(findings, "/input/doc_receipt/exits", "收据 exits 必须是数组"); return ans_shas, ans_items, raw_findings, merged_rubric, conflicts
    ind = receipt.get("independence")
    reviewers = ind.get("reviewers") if isinstance(ind, Mapping) else None
    if not isinstance(reviewers, list) or len(reviewers) != len(c_shards):
        _stale(findings, "/input/doc_receipt/independence/reviewers", "执行证明列表缺失或与正文分片数不一致"); reviewers = None
    exec_obj, exec_raw, exec_err = _read_checked_json(reader, ref.get("exec_path"), ref.get("exec_sha256"), ref.get("exec_bytes_len"), doc_review.EXEC_SCHEMA)
    if exec_obj is None or exec_obj.get("exits") != exits or exec_obj.get("reviewers") != reviewers or exec_obj.get("artifact") != receipt.get("artifact"):
        _stale(findings, "/input/doc_receipt/exec", exec_err or "宿主执行事实文件与收据 exits/reviewers 不一致")
    if trusted_exec_sha256 is not None and (not doc_review.is_hex64(trusted_exec_sha256) or ref.get("exec_sha256") != trusted_exec_sha256 or exec_raw is None or sha256_hex(exec_raw) != trusted_exec_sha256):
        _stale(findings, "/input/doc_receipt/exec", "宿主受信执行摘要与收据绑定不匹配")
    win_by_shard: dict[int, Mapping[str, Any]] = {}
    for pos, ex in enumerate(exits):
        if not isinstance(ex, Mapping) or (ex.get("exit_code") is not None and not is_int(ex.get("exit_code"))):
            _stale(findings, f"/input/doc_receipt/exits/{pos}", "收据 exit 条目结构或 exit_code 非法"); continue
        sidx = ex.get("shard_index")
        if not is_int(sidx) or sidx not in expected_idx:
            _stale(findings, f"/input/doc_receipt/exits/{pos}", f"exit.shard_index={sidx!r} 超出正文分片范围"); continue
        if ex.get("ok") is True:
            ch, ro = ex.get("channel"), ex.get("read_only")
            valid_win = (
                ex.get("terminal") == "succeeded" and ex.get("exit_code") == 0
                and isinstance(ch, str) and ch in doc_review.REAL_READONLY_CHANNELS
                and isinstance(ro, str) and ro in doc_review.READONLY_PROOFS
                and is_int(ex.get("group_index")) and isinstance(ex.get("provider"), str) and bool(ex["provider"].strip())
                and isinstance(ex.get("model"), str) and bool(ex["model"].strip())
                and doc_review.is_hex64(ex.get("request_hash")) and doc_review.is_hex64(ex.get("answer_sha256")) and doc_review.is_hex64(ex.get("prompt_sha256"))
            )
            if not valid_win: _stale(findings, f"/input/doc_receipt/exits/{pos}", f"分片 {sidx} 成功尝试字段矛盾、缺只读凭据或非真实通道")
            elif sidx in win_by_shard: _stale(findings, f"/input/doc_receipt/exits/{pos}", f"分片 {sidx} 存在重复成功尝试")
            else: win_by_shard[sidx] = ex
        elif ex.get("terminal") == "succeeded":
            _stale(findings, f"/input/doc_receipt/exits/{pos}", f"分片 {sidx} 失败尝试却标 terminal=succeeded")
    raw_af, af_map = receipt.get("answer_files"), {}
    if not isinstance(raw_af, list) or len(raw_af) != len(c_shards):
        _stale(findings, "/input/doc_receipt/answer_files", "答卷清单缺失或与正文分片数不一致")
    else:
        for pos, af in enumerate(raw_af):
            if not isinstance(af, Mapping) or not is_int(sidx := af.get("shard_index")) or sidx not in expected_idx or sidx in af_map:
                _stale(findings, f"/input/doc_receipt/answer_files/{pos}", "答卷清单 shard_index 重复或越界")
            else: af_map[sidx] = af
    seen_ans_keys: set[str] = set()
    proof_keys = ("shard_index", "channel", "provider", "model", "group_index", "read_only", "request_hash", "prompt_sha256")
    for idx in sorted(expected_idx):
        win, af = win_by_shard.get(idx), af_map.get(idx)
        proof = reviewers[idx - 1] if reviewers is not None else None
        proof_ok = (isinstance(proof, Mapping) and win is not None and isinstance(proof.get("read_only"), str) and proof["read_only"] in doc_review.READONLY_PROOFS
                    and isinstance(proof.get("channel"), str) and proof["channel"] in doc_review.REAL_READONLY_CHANNELS
                    and all(proof.get(k) == win.get(k) for k in proof_keys)
                    and (idx not in expected_prompts or win.get("prompt_sha256") == expected_prompts[idx]))
        if win is None or af is None or not proof_ok or af.get("sha256") != win.get("answer_sha256"):
            _stale(findings, f"/input/doc_receipt/answers/{idx}", f"分片 {idx} 缺少唯一真实只读成功尝试、执行证明或答卷绑定"); continue
        if author_channel is not None and not review_schema.independence_from_proof(proof, author_channel)[0]:
            _stale(findings, "/input/doc_receipt/independence", f"分片 {idx} 评审通道与作者通道相同或缺少独立凭据")
        a_obj, a_raw, a_err = _read_checked_json(reader, af.get("path"), af.get("sha256"), af.get("bytes_len"), None)
        dec, dec_err = doc_review.decode_doc_answer(a_raw) if a_raw is not None else (None, a_err)
        if a_obj is None or dec is None or dec.get("snapshot_sha256") != expected_sha:
            _stale(findings, f"/input/doc_receipt/answers/{idx}", dec_err or a_err or f"分片 {idx} 答卷 snapshot_sha256 不匹配"); continue
        if isinstance(dec.get("rubric"), dict): doc_review._merge_nested(merged_rubric, dec["rubric"], conflicts, "/rubric")
        raw_findings.extend(dict(it) for it in (dec.get("findings") or ()))
        ans_shas[idx], per_shard, allowed_keys = af["sha256"], {}, expected_buckets.get(idx, set())
        for it in dec["items"]:
            k = doc_review.valid_item_key(it.get("key"))
            v, r, ev = it.get("verdict"), it.get("reason"), it.get("evidence")
            if not k or k not in allowed_keys or k in seen_ans_keys or not isinstance(v, str) or v not in doc_review.ITEM_VERDICTS or not isinstance(r, str) or not r.strip() or not isinstance(ev, Mapping):
                _stale(findings, f"/input/doc_receipt/answers/{idx}", f"分片 {idx} 原始答卷含非法、越界、未分配或重复键: {it.get('key')!r}"); continue
            seen_ans_keys.add(k); per_shard[k] = {"verdict": v, "reason": r.strip(), "evidence": dict(ev)}
        ans_items[idx] = per_shard
    rep_rev = report.get("reviewer") if isinstance(report.get("reviewer"), Mapping) else {}
    if reviewers and rep_rev.get("channel") != reviewers[-1]:
        _stale(findings, "/reviewer/channel", "主报告 reviewer.channel 与执行证明末片不一致")
    return ans_shas, ans_items, doc_review._dedup_dicts(raw_findings), merged_rubric, conflicts

def _replay_upstream_lines(
    root: str | Path | None, report: Mapping[str, Any], receipt: Mapping[str, Any],
    expected_artifact: Mapping[str, Any], expected_scope: Mapping[str, Any], raw: bytes | None,
    upstream_excerpts: Mapping[str, Sequence[tuple[int, str]]] | None, expected_pins: Sequence[Mapping[str, Any]] | None,
    expected_materials: Mapping[str, str] | None, findings: list[dict[str, str]],
) -> tuple[dict[str, dict[int, str]], dict[str, list[tuple[int, str]]], dict[str, Any] | None, list[dict[str, Any]]]:
    up_decl = receipt.get("upstream_lines")
    rep_in = report.get("input") if isinstance(report.get("input"), Mapping) else {}
    mats = rep_in.get("materials")
    art_p, art_s = str(expected_artifact.get("path", "")), expected_artifact.get("sha256")
    cur_block: dict[str, Any] | None = None
    if raw is not None:
        try: cur_block, _ = _parse_doc_block(str(expected_artifact.get("kind", "")), art_p, raw.decode("utf-8"))
        except UnicodeError: cur_block = None
    if not isinstance(mats, Mapping) or mats.get(art_p) != art_s:
        _stale(findings, "/input/materials", "主报告 input.materials 缺失或与候选快照哈希不匹配")
    if expected_pins is not None and (receipt.get("pins") != list(expected_pins) or rep_in.get("pins") != list(expected_pins)):
        _stale(findings, "/input/pins", "收据或主报告 pins 与权威 pins 不一致")
    if upstream_excerpts is not None:
        exp_decl = {m: sorted(int(ln) for ln, _ in rows) for m, rows in upstream_excerpts.items() if isinstance(m, str)}
        exp_ex = {m: [(int(ln), str(txt)) for ln, txt in rows] for m, rows in upstream_excerpts.items() if isinstance(m, str)}
        if not isinstance(up_decl, Mapping) or dict(up_decl) != exp_decl:
            _stale(findings, "/input/doc_receipt/upstream_lines", "收据声明的上游展示行与权威片段不一致")
        if isinstance(mats, Mapping):
            if expected_materials is not None and dict(mats) != dict(expected_materials):
                _stale(findings, "/input/materials", "主报告 materials 与权威材料映射不一致")
            elif any(not doc_review.is_hex64(mats.get(m)) for m in exp_decl):
                _stale(findings, "/input/materials", "主报告 materials 缺少已展示上游材料摘要")
        return {m: dict(rows) for m, rows in exp_ex.items()}, exp_ex, cur_block, list(expected_pins or (receipt.get("pins") if isinstance(receipt.get("pins"), list) else ()))
    if root is not None and raw is not None:
        root_p, kind = Path(root), str(expected_artifact.get("kind", ""))
        prev_b = _block_for(root_p, kind, str(expected_artifact.get("id", "")), expected_artifact["rev"] - 1) if (kind == "arch" and isinstance(expected_artifact.get("rev"), int) and expected_artifact["rev"] > 1) else None
        up_probs: list[dict[str, str]] = []
        _, auth_pins = _doc_scope_pins(root_p, kind, cur_block, prev_b, up_probs, declared_pins=rep_in.get("pins")) if cur_block is not None else ({}, [])
        if cur_block is None or receipt.get("pins") != auth_pins or rep_in.get("pins") != auth_pins:
            _stale(findings, "/input/pins", "收据或主报告 pins 与候选权威 pins 不一致")
        exp_mats, exp_excerpts = _upstream_material_excerpts(root_p, auth_pins, expected_scope, cur_block or {}, up_probs)
        exp_decl = {m: sorted(ln for ln, _ in rows) for m, rows in exp_excerpts.items()}
        full_mats = {art_p: art_s, **exp_mats}
        if up_probs or not isinstance(mats, Mapping) or dict(mats) != full_mats or not isinstance(up_decl, Mapping) or dict(up_decl) != exp_decl:
            _stale(findings, "/input/doc_receipt/upstream_lines", "收据上游材料映射或展示行号与权威重算不一致")
        return {m: dict(rows) for m, rows in exp_excerpts.items()}, exp_excerpts, cur_block, auth_pins
    if (isinstance(up_decl, Mapping) and up_decl) or (up_decl is not None and not isinstance(up_decl, Mapping)):
        _stale(findings, "/input/doc_receipt/upstream_lines", "收据声明了上游展示行但重放缺少 root 或 upstream_excerpts")
    return {}, {}, cur_block, list(expected_pins or (receipt.get("pins") if isinstance(receipt.get("pins"), list) else ()))

def _facts_valid(kind: str, mode: str, stage: str, root: str | Path | None, cur_block: Mapping[str, Any], auth_pins: Sequence[Mapping[str, Any]], facts: Mapping[str, Any]) -> bool:
    if kind == "drawing":
        if facts.get("ac_refs") != drawing_ac_refs(cur_block): return False
        if root is not None:
            ap = next((p for p in auth_pins if p.get("kind") == "arch"), {})
            if facts.get("arch") != (_arch_block(Path(root), ap["id"], ap["rev"]) if isinstance(ap.get("id"), str) and isinstance(ap.get("rev"), int) else None): return False
        return True
    if kind == "prd": return isinstance(facts.get("omissions"), list) if mode == "baseline" else (facts.get("level") == review_rubric.delta_level(stage) and isinstance(facts.get("impact"), Mapping))
    if kind == "arch": return isinstance(facts.get("candidates"), list)
    if kind == "milestones" and mode == "delta": return isinstance(ts := facts.get("to_state"), Mapping) and isinstance(ts.get("provable"), bool) and isinstance(ts.get("gaps"), list)
    return True

def verify_document_receipt(
    report: Any, expected_artifact: Mapping[str, Any], expected_scope: Mapping[str, Any], *,
    file_reader: Callable[[str], bytes], raw: bytes | None = None, require_execution: bool = True,
    root: str | Path | None = None, upstream_excerpts: Mapping[str, Sequence[tuple[int, str]]] | None = None,
    expected_pins: Sequence[Mapping[str, Any]] | None = None, expected_materials: Mapping[str, str] | None = None,
    expected_facts: Mapping[str, Any] | None = None, expected_inherited: Mapping[tuple[str, str], Mapping[str, Any]] | None = None,
    verify_inherited_src: Callable[[tuple[str, str], Mapping[str, Any]], bool] | None = None,
    trusted_exec_sha256: str | None = None, author_channel: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """从版本化收据、宿主执行事实、历史机器事实、分片证据、候选原文与原始答卷完整重放逐项覆盖（DRW-0056/T02）。"""
    findings, empty = [], {f: [] for f in review_schema.COVERAGE_FIELDS}
    is_int = lambda v: isinstance(v, int) and not isinstance(v, bool)
    done = lambda cov, its, rec, smap: {"ok": not findings, "code": findings[0]["code"] if findings else "", "findings": findings, "coverage": cov, "items": its, "receipt": rec, "shard_sha_by_pair": smap}
    if not isinstance(report, Mapping):
        findings.append(_finding("E_TYPE_MISMATCH", "/", "报告必须是对象")); return done(empty, [], None, {})
    ref = (report.get("input") or {}).get("doc_receipt") if isinstance(report.get("input"), Mapping) else None
    receipt, _, err = _read_checked_json(file_reader, ref.get("path"), ref.get("sha256"), ref.get("bytes_len"), doc_review.RECEIPT_SCHEMA) if isinstance(ref, Mapping) else (None, None, "报告缺少版本化文档执行收据绑定")
    if receipt is None:
        _stale(findings, "/input/doc_receipt", err); return done(empty, [], None, {})
    if require_execution and raw is None:
        _stale(findings, "/input/doc_receipt/raw", "执行重放必须提供经哈希校验的候选原文 raw"); return done(empty, [], receipt, {})
    rec_art = receipt.get("artifact")
    if not isinstance(rec_art, Mapping) or any(rec_art.get(k) != expected_artifact.get(k) for k in doc_review.ART_KEYS) or (raw is not None and sha256_hex(raw) != expected_artifact.get("sha256")):
        _stale(findings, "/input/doc_receipt/artifact", "执行收据或字节快照与候选对象不一致")
    if require_execution and isinstance(snap := receipt.get("snapshot"), Mapping):
        try: sraw = file_reader(snap["path"]) if isinstance(snap.get("path"), str) else None
        except (OSError, KeyError): sraw = None
        if sraw != raw or snap.get("sha256") != expected_artifact.get("sha256") or snap.get("bytes_len") != expected_artifact.get("bytes_len"):
            _stale(findings, "/input/doc_receipt/snapshot", "收据绑定的原文快照缺失或与候选字节不一致")
    c_err = _check_content_shards(receipt.get("content_shards"), expected_artifact.get("bytes_len"), raw)
    if c_err: _stale(findings, "/input/doc_receipt/content_shards", c_err)
    shard_lines_map, shard_texts = {}, {}
    if raw is not None and not c_err and isinstance(receipt.get("content_shards"), list):
        try: shard_lines_map, shard_texts = doc_review.shard_line_maps(raw, receipt["content_shards"])
        except UnicodeError as exc: _stale(findings, "/input/doc_receipt/content_shards", f"正文分片边界非 UTF-8: {exc}")
    replay_up_lines, replay_up_ex, cur_block, auth_pins = _replay_upstream_lines(root, report, receipt, expected_artifact, expected_scope, raw, upstream_excerpts, expected_pins, expected_materials, findings)
    replay_facts: dict[str, Any] | None = dict(expected_facts) if expected_facts is not None else None
    if require_execution:
        fref = receipt.get("facts_file")
        f_obj, _, f_err = _read_checked_json(file_reader, fref.get("path"), fref.get("sha256"), fref.get("bytes_len"), doc_review.FACTS_SCHEMA) if isinstance(fref, Mapping) else (None, None, "收据缺少历史机器事实文件 facts_file")
        if f_obj is None or f_obj.get("artifact") != rec_art or not isinstance(f_obj.get("facts"), Mapping):
            _stale(findings, "/input/doc_receipt/facts_file", f_err or "历史机器事实文件与候选快照不匹配")
        elif expected_facts is not None and dict(f_obj["facts"]) != dict(expected_facts):
            _stale(findings, "/input/doc_receipt/facts_file", "历史机器事实文件与宿主预期事实不一致")
        elif replay_facts is None:
            replay_facts = dict(f_obj["facts"])
        if replay_facts is not None and cur_block is not None and not _facts_valid(str(expected_artifact.get("kind", "")), str(report.get("mode", "")), str(report.get("stage", "")), root, cur_block, auth_pins, replay_facts):
            _stale(findings, "/input/doc_receipt/facts_file", "历史机器事实与候选对象或阶段口径不匹配")
    e_shards = receipt.get("evidence_shards")
    if not isinstance(e_shards, list) or len(e_shards) != ref.get("shard_count"):
        _stale(findings, "/input/doc_receipt/evidence_shards", "证据分片数量与主报告绑定不一致"); return done(empty, [], receipt, {})
    if sha256_hex(canonical_bytes([s.get("sha256") for s in e_shards if isinstance(s, Mapping)])) != ref.get("shards_sha256"):
        _stale(findings, "/input/doc_receipt/shards_sha256", "证据分片总哈希不一致")
    items, seen, shard_by_pair, verified_cov = [], set(), {}, {f: [] for f in review_schema.COVERAGE_FIELDS}
    verified_inh: set[tuple[str, str]] = set()
    missing_inh: set[tuple[str, str]] = set()
    current_rows: list[tuple[int, str, str, Mapping[str, Any]]] = []
    for idx, entry in enumerate(e_shards, 1):
        s_obj, _, s_err = _read_checked_json(file_reader, entry.get("path"), entry.get("sha256"), entry.get("bytes_len"), doc_review.SHARD_SCHEMA) if isinstance(entry, Mapping) else (None, None, "分片清单条目损坏")
        s_art = s_obj.get("artifact") if isinstance(s_obj, Mapping) else None
        if s_obj is None or not isinstance(s_obj.get("items"), list) or not isinstance(s_art, Mapping) or s_art.get("sha256") != expected_artifact.get("sha256"):
            _stale(findings, f"/evidence_shards/{idx}", s_err or "证据分片快照/items 不匹配"); continue
        for row in s_obj["items"]:
            fld, key = (row.get("field"), doc_review.valid_item_key(row.get("key"))) if isinstance(row, Mapping) else (None, "")
            pair = (str(fld or ""), key)
            if not isinstance(row, Mapping) or fld not in review_schema.COVERAGE_FIELDS or not key or pair in seen:
                _stale(findings, f"/evidence_shards/{idx}", f"分片项非法、键含首尾空白或重复 {pair}"); continue
            seen.add(pair); items.append(dict(row)); shard_by_pair[pair] = entry["sha256"]
            if row.get("status") != "covered":
                if row.get("source") == "inherited": missing_inh.add(pair)
                continue
            src_kind = row.get("source")
            if src_kind == "current": current_rows.append((idx, fld, key, row))
            elif src_kind == "inherited":
                src = row.get("inherited_from")
                ok_meta = isinstance(src, Mapping) and all(doc_review.is_hex64(src.get(h)) for h in doc_review.INHERIT_SHAS) and is_int(src.get("artifact_rev")) and 1 <= src["artifact_rev"] < expected_artifact.get("rev", 0)
                has_auth = expected_inherited is not None or verify_inherited_src is not None
                ok_exp = expected_inherited is None or (pair in expected_inherited and expected_inherited[pair].get("inherited_from") == src)
                ok_chain = verify_inherited_src is None or (ok_meta and verify_inherited_src(pair, src))
                if not (has_auth and ok_meta and ok_exp and ok_chain and row.get("verdict") == "clear"):
                    _stale(findings, f"/evidence_shards/{idx}", f"继承项 {key} 来源元数据残缺、版本非法或与权威来源不匹配"); continue
                verified_inh.add(pair); verified_cov[fld].append(key)
            else: _stale(findings, f"/evidence_shards/{idx}", f"covered 项 {key} 含未知来源 source={src_kind!r}")
    exp_pairs, expected_buckets, expected_prompts = doc_review.scope_pairs(expected_scope), {}, {}
    if require_execution and not c_err and isinstance(receipt.get("content_shards"), list) and shard_texts and raw is not None:
        raw_txt = raw.decode("utf-8")
        replay_sh = [{"index": cs["index"], "total": cs["total"], "start_line": cs.get("start_line", 1), "end_line": cs.get("end_line", 1), "start_byte": cs["start_byte"], "end_byte": cs["end_byte"], "text": shard_texts[cs["index"]], "lines": sorted(shard_lines_map[cs["index"]].items())} for cs in receipt["content_shards"]]
        bkt_list = doc_review.assign_pending_buckets(replay_sh, [p for p in exp_pairs if p not in verified_inh and p not in missing_inh], raw_txt)
        expected_buckets = {sh["index"]: {k for _, k in bkt} for sh, bkt in zip(replay_sh, bkt_list)}
        if replay_facts is not None:
            mat_labels = sorted({str(expected_artifact.get("path", "")), *replay_up_lines})
            for sh, bkt in zip(replay_sh, bkt_list):
                expected_prompts[sh["index"]] = sha256_hex(doc_review.build_doc_prompt(expected_artifact, str(report.get("mode", "")), str(report.get("stage", "")), sh, [k for _, k in bkt], auth_pins, replay_facts, mat_labels, upstream_excerpts=replay_up_ex).encode("utf-8"))
    ans_shas, ans_items, merged_findings, merged_rubric, conflicts = _verify_shard_executions(report, ref, receipt, expected_artifact.get("sha256"), file_reader, expected_buckets, expected_prompts, findings, trusted_exec_sha256=trusted_exec_sha256, author_channel=author_channel) if (require_execution and not c_err and shard_lines_map) else ({}, {}, [], {}, [])
    for idx, fld, key, row in current_rows:
        if require_execution:
            sidx = row.get("shard_index")
            ans_row = ans_items.get(sidx, {}).get(key) if is_int(sidx) else None
            if ans_row is None or ans_shas.get(sidx) != row.get("answer_sha256") or row.get("verdict") != ans_row["verdict"] or row.get("reason") != ans_row["reason"] or row.get("evidence") != ans_row["evidence"]:
                _stale(findings, f"/evidence_shards/{idx}", f"本轮项 {key} 的判级/理由/引文与分片 {sidx} 原始答卷不匹配"); continue
            if sidx not in shard_lines_map:
                _stale(findings, f"/evidence_shards/{idx}", f"本轮项 {key} 缺少分片 {sidx} 原文行映射"); continue
            ev_ok, ev_err = doc_review.verify_evidence(row.get("evidence"), replay_up_lines, art_path=str(expected_artifact.get("path", "")), shard_lines=shard_lines_map[sidx])
            if not ev_ok: _stale(findings, f"/evidence_shards/{idx}", f"本轮项 {key} 引文重核失败: {ev_err}"); continue
        verified_cov[fld].append(key)
    if require_execution and not c_err and shard_lines_map:
        if conflicts: _stale(findings, "/rubric", f"跨分片原始答卷存在冲突: {conflicts}")
        if report.get("findings") != merged_findings: _stale(findings, "/findings", "主报告 findings 与原始答卷重建结果不一致")
        if (report.get("rubric") or {}) != merged_rubric: _stale(findings, "/rubric", "主报告 rubric 与原始答卷重建结果不一致")
        raw_conc = report.get("conclusion")
        if raw_conc in review_schema.PASSING_CONCLUSIONS:
            exp_pass = "pass" if not merged_findings else "pass-with-notes"
            if review_schema.conclusion_from_findings(merged_findings) == "fail" or raw_conc != exp_pass or receipt.get("verdict") != raw_conc or (any(it.get("verdict") == "finding" for it in items if it.get("status") == "covered") and not merged_findings):
                _stale(findings, "/conclusion", "主报告通过结论与原始答卷 findings 或项判级矛盾")
            elif cur_block is not None and replay_facts is not None and any(f.get("severity") == "block" for f in doc_review._run_rubric(str(expected_artifact.get("kind", "")), str(report.get("mode", "")), report, cur_block, replay_facts)["findings"]):
                _stale(findings, "/rubric", "基于原始答卷重跑 rubric 存在阻断 finding，不得声明通过")
    rebuilt, raw_cov = {f: sorted(verified_cov[f]) for f in review_schema.COVERAGE_FIELDS}, report.get("coverage")
    if not isinstance(raw_cov, Mapping): _stale(findings, "/coverage", "主报告 coverage 必须是对象")
    else:
        bad_cov = [f for f in review_schema.COVERAGE_FIELDS if not isinstance(raw_cov.get(f), list) or not all(isinstance(x, str) for x in raw_cov[f])]
        if bad_cov: _stale(findings, f"/coverage/{bad_cov[0]}", f"主报告 coverage.{bad_cov[0]} 必须是字符串数组")
        elif rebuilt != {f: sorted(raw_cov[f]) for f in review_schema.COVERAGE_FIELDS}: _stale(findings, "/coverage", "主报告 coverage 与分片收据重建结果不一致")
    exp_set = set(exp_pairs)
    if extra := sorted(seen - exp_set): _stale(findings, "/coverage", f"收据包含 scope 外额外项: {extra}")
    findings.extend(_finding("E_FIELD_MISSING", f"/coverage/{f}", f"重建收据缺少应审项 {k}") for f, k in sorted(exp_set) if k not in rebuilt[f])
    return done(rebuilt, items, receipt, shard_by_pair)

def _upstream_material_excerpts(root: Path, pins: Sequence[Mapping[str, Any]], scope: Mapping[str, Any], block: Mapping[str, Any], findings: list[dict[str, str]] | None = None) -> tuple[dict[str, str], dict[str, list[tuple[int, str]]]]:
    """从已验证上游 pin 对应的真实注册文件提取带精确行号的适用片段，读不到 fail-closed（P1-5）。"""
    tokens = {k for _, k in doc_review.scope_pairs(scope)}
    for m in (block.get("architecture") or {}).get("modules") or () if isinstance(block.get("architecture"), Mapping) else ():
        if isinstance(m, Mapping) and isinstance(m.get("id"), str): tokens.add(m["id"])
    up_mats, up_excerpts = {}, {}
    valid_pins = [p for p in pins if isinstance(p, Mapping) and _explicit_pin_problem(p) is None]
    for pin in sorted(valid_pins, key=lambda p: (str(p["kind"]), str(p["id"]), int(p["rev"]))):
        try: cur = review_store.read_registered(root, pin["kind"], pin["id"], pin["rev"]); up_raw = (root / cur["path"]).read_bytes()
        except (review_store.StoreError, OSError) as exc:
            if findings is not None: findings.append(_facts_problem(f"{pin['kind']}/{pin['id']}.rev{pin['rev']}", f"已验证上游材料不可读: {getattr(exc, 'detail', str(exc))}"))
            continue
        up_path, up_sha = cur["path"], sha256_hex(up_raw)
        up_mats[up_path] = up_sha
        lines = up_raw.decode("utf-8", errors="replace").splitlines()
        picked = [(i, ln[:160]) for i, ln in enumerate(lines, 1) if any(tok in ln for tok in tokens)][:10] or [(i, ln[:160]) for i, ln in enumerate(lines[:6], 1)]
        if picked: up_excerpts[up_path] = picked
    return up_mats, up_excerpts

def _baseline_block_for(root: Path, kind: str, aid: str, rev: int) -> dict[str, Any] | None:
    if kind == "drawing": return _block_for(root, "drawing", aid, rev, require_text=True)
    if kind == "milestones":
        try:
            review_store.registered_content_hash(root, "milestones", review_store.PLAN_ID, rev)
            data = json.loads((root / PLAN_PATH).read_text(encoding="utf-8"))
        except (review_store.StoreError, OSError, UnicodeError, ValueError): return None
        return data if isinstance(data, dict) else None
    return _block_for(root, kind, aid, rev)

def _verify_prior_identity(root: Path, kind: str, p_art: Mapping[str, Any], p_rev: int, prior_block: Mapping[str, Any] | None, findings: list[dict[str, str]]) -> None:
    """核对前版机器块 ID/revision 与已注册内容哈希（含 milestones 确认计划 plan_digest），拒绝注册投影与未注册草稿。"""
    if prior_block is None: return
    if kind in review_model._DECLARED_ID:
        if kind == "drawing" and prior_block.get("schema") == drawing_registry.ARTIFACT_SCHEMA:
            _stale(findings, "/input/prior/artifact", "图纸注册 JSON 投影不能替代受评正文机器块"); return
        if prior_block.get(review_model._DECLARED_ID[kind]) != p_art["id"] or prior_block.get("revision") != p_rev:
            _stale(findings, "/input/prior/artifact", "前版机器块内 ID/revision 与前报声明版本不一致"); return
        try: reg_hash = review_store.registered_content_hash(root, kind, p_art["id"], p_rev)
        except review_store.StoreError as exc: _stale(findings, "/input/prior/artifact", f"无法核对已注册前版内容哈希: {exc.detail}"); return
        if review_model._draft_hash(root, kind, str(p_art.get("path") or ""), block=prior_block) != reg_hash:
            _stale(findings, "/input/prior/artifact", "前版内容哈希与已注册版本不符：未注册工作稿不得作为继承来源")
    elif kind == "milestones":
        if p_art.get("id") != review_model.MILESTONES_ID or prior_block.get("schema") == milestones.PLAN_SCHEMA:
            _stale(findings, "/input/prior/artifact", f"前版里程碑候选身份非法: {p_art.get('id')!r}"); return
        try:
            ev = next((e for e in Ledger(root).verified_events() if e.get("type") == "milestones.confirmed" and e.get("object") == {"kind": "milestone", "id": review_store.PLAN_ID, "rev": p_rev}), None)
            plan_doc = milestones.plan_document(prior_block)
        except Exception as exc: _stale(findings, "/input/prior/artifact", f"无法核对前版里程碑确认事件: {exc}"); return
        exp_dig = (ev.get("payload") or {}).get("plan_digest") if isinstance(ev, Mapping) else None
        if not doc_review.is_hex64(exp_dig) or sha256_hex(canonical_bytes(plan_doc)) != exp_dig:
            _stale(findings, "/input/prior/artifact", f"前版里程碑 rev{p_rev} 缺少匹配的确认事件 plan_digest，不得继承")

def _pins_equivalent(root: Path, kind: str, block: Mapping[str, Any], cur_map: Mapping[tuple[str, str], Mapping[str, Any]] | None, pri_map: Mapping[tuple[str, str], Mapping[str, Any]] | None) -> bool:
    return (cur_map is not None and pri_map is not None and set(cur_map) == set(pri_map)
            and all((cpin["hash"] == pri_map[k]["hash"]) if cpin["rev"] == pri_map[k]["rev"]
                    else slice_digest.verify_upstream_pin(k[0], _block_for(root, k[0], k[1], pri_map[k]["rev"]), _block_for(root, k[0], k[1], cpin["rev"]), slice_digest.consumer_subscription(kind, block, k[0], k[1])).equivalent
                    for k, cpin in cur_map.items()))

def _hops_preserve_item(
    root: Path, kind: str, aid: str, srev: int, cur_rev: int, prev_revs: list[int],
    src_blk: Mapping[str, Any], src_pmap: Mapping[tuple[str, str], Mapping[str, Any]] | None,
    cur_blk: Mapping[str, Any], cur_pmap: Mapping[tuple[str, str], Mapping[str, Any]] | None,
    pair: tuple[str, str], mid_cache: dict[int, tuple[Mapping[str, Any], dict[tuple[str, str], dict[str, Any]]] | None],
) -> bool:
    nodes: list[tuple[Mapping[str, Any], Mapping[tuple[str, str], Mapping[str, Any]] | None]] = [(src_blk, src_pmap)]
    for mr in [r for r in prev_revs if srev < r < cur_rev]:
        if mr not in mid_cache:
            mb = _baseline_block_for(root, kind, aid, mr)
            mp: list[dict[str, str]] = []
            if mb is not None and kind != "milestones": _verify_prior_identity(root, kind, {"id": aid, "path": ""}, mr, mb, mp)
            prev_mb = _block_for(root, kind, aid, mr - 1) if (kind == "arch" and mr > 1) else None
            _, m_pins = _doc_scope_pins(root, kind, mb, prev_mb, mp) if (mb is not None and not mp) else ({}, [])
            m_pmap = _verified_pin_map(root, m_pins, m_pins, mp, "/input/prior/pins") if (mb is not None and not mp) else None
            mid_cache[mr] = (mb, m_pmap) if (mb is not None and m_pmap is not None and not mp) else None
        if (cached := mid_cache[mr]) is None: return False
        nodes.append(cached)
    nodes.append((cur_blk, cur_pmap))
    for (b1, pm1), (b2, pm2) in zip(nodes, nodes[1:]):
        d1, d2 = _item_digests(kind, b1).get(pair), _item_digests(kind, b2).get(pair)
        if not d1 or d1 != d2 or not _pins_equivalent(root, kind, b2, pm2, pm1): return False
    return True

def _verify_prior_node(
    root: Path, kind: str, aid: str, rev: int, rep: Any, raw: bytes | None, reader: Callable[[str], bytes] | None,
    prev_revs: list[int], prior_chain: Mapping[int, Mapping[str, Any]] | None,
    cache: dict[int, Any], mid_cache: dict[int, Any], *,
    facts: Mapping[str, Any] | None = None, trusted_exec_sha256: str | None = None, author_channel: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    findings: list[dict[str, str]] = []
    p_in = rep.get("input") if isinstance(rep, Mapping) else None
    p_art = p_in.get("artifact") if isinstance(p_in, Mapping) else None
    p_ref = p_in.get("doc_receipt") if isinstance(p_in, Mapping) else None
    if not isinstance(p_art, Mapping) or p_art.get("kind") != kind or p_art.get("id") != aid or p_art.get("rev") != rev:
        _stale(findings, "/input/prior/artifact", f"前报绑定与目标 ({kind},{aid},rev{rev}) 不兼容"); return None, findings
    if not callable(reader):
        _stale(findings, "/input/prior/receipt", "缺少前报收据读取器，无法重放验证前报"); return None, findings
    verified_raw: bytes | None = None
    if raw is not None:
        if isinstance(raw, bytes) and sha256_hex(raw) == p_art.get("sha256") and len(raw) == p_art.get("bytes_len"): verified_raw = raw
        else: _stale(findings, "/input/prior/artifact", "前报与其自身快照字节不匹配")
    else:
        rec_p, _, rerr = _read_checked_json(reader, p_ref.get("path"), p_ref.get("sha256"), p_ref.get("bytes_len"), doc_review.RECEIPT_SCHEMA) if isinstance(p_ref, Mapping) else (None, None, "前报缺收据绑定")
        snap = rec_p.get("snapshot") if isinstance(rec_p, Mapping) else None
        try: sraw = reader(snap["path"]) if isinstance(snap, Mapping) and isinstance(snap.get("path"), str) else None
        except (OSError, KeyError): sraw = None
        if sraw is not None and sha256_hex(sraw) == p_art.get("sha256") and len(sraw) == p_art.get("bytes_len"): verified_raw = sraw
        else: _stale(findings, "/input/prior/artifact", rerr or "前报缺少可核对的受评原文快照")
    prior_block = None
    if verified_raw is not None:
        try: prior_block, p_probs = _parse_doc_block(kind, str(p_art.get("path") or ""), verified_raw.decode("utf-8"))
        except UnicodeError: prior_block, p_probs = None, []
        if prior_block is None or p_probs: _stale(findings, "/input/prior/artifact", "前版快照机器块不可解析")
        else: _verify_prior_identity(root, kind, p_art, rev, prior_block, findings)
    p_pins = p_in.get("pins") if isinstance(p_in, Mapping) else None
    prev_of_prior = _block_for(root, kind, aid, rev - 1) if (kind == "arch" and rev > 1) else None
    p_pin_probs: list[dict[str, str]] = []
    prior_scope, prior_req_pins = _doc_scope_pins(root, kind, prior_block, prev_of_prior, p_pin_probs, declared_pins=p_pins) if prior_block is not None else ({f: [] for f in review_schema.COVERAGE_FIELDS}, [])
    if p_pin_probs: _stale(findings, "/input/prior/pins", p_pin_probs[0]["message"])
    pri_map = _verified_pin_map(root, p_pins, prior_req_pins if prior_block is not None else None, findings, "/input/prior/pins")
    if findings or prior_block is None or verified_raw is None: return None, findings
    def _verify_edge(pair: tuple[str, str], src: Mapping[str, Any]) -> bool:
        srev = src.get("artifact_rev")
        if not isinstance(srev, int) or isinstance(srev, bool) or srev < 1 or srev >= rev or (prev_revs and srev not in prev_revs): return False
        if not isinstance(prior_chain, Mapping) or not isinstance(anc := prior_chain.get(srev), Mapping): return False
        if srev not in cache:
            anode, _ = _verify_prior_node(root, kind, aid, srev, anc.get("report"), anc.get("raw"), anc.get("file_reader") or reader, prev_revs, prior_chain, cache, mid_cache, facts=anc.get("facts"), trusted_exec_sha256=anc.get("trusted_exec_sha256"), author_channel=anc.get("author_channel"))
            cache[srev] = anode
        if (anode := cache[srev]) is None: return False
        if sha256_hex(canonical_bytes(anode["report"])) != src.get("report_sha256") or not isinstance(anode["ref"], Mapping) or anode["ref"].get("sha256") != src.get("receipt_sha256") or anode["artifact"].get("sha256") != src.get("artifact_sha256"):
            return False
        clear_p = {(it["field"], it["key"]) for it in anode["verified"]["items"] if it.get("status") == "covered" and it.get("verdict") == "clear"}
        anc_d = _item_digests(kind, anode["block"]).get(pair)
        return pair in clear_p and anode["verified"]["shard_sha_by_pair"].get(pair) == src.get("shard_sha256") and anc_d == src.get("item_digest") and _hops_preserve_item(root, kind, aid, srev, rev, prev_revs, anode["block"], anode["pin_map"], prior_block, pri_map, pair, mid_cache)
    ver = verify_document_receipt(rep, p_art, prior_scope, file_reader=reader, raw=verified_raw, require_execution=True, root=root, expected_facts=facts, verify_inherited_src=_verify_edge, trusted_exec_sha256=trusted_exec_sha256, author_channel=author_channel)
    if not ver["ok"]: findings.extend(ver["findings"]); return None, findings
    rec = ver["receipt"] or {}
    if not (rec.get("verdict") in review_schema.PASSING_CONCLUSIONS and rec.get("verdict") == rep.get("conclusion") and (rec.get("independence") or {}).get("declared") is True and (rep.get("reviewer") or {}).get("independence_declared") is True and rec.get("pins") == p_pins):
        _stale(findings, "/input/prior", "前报收据未通过、未独立或 pins 与报告不一致，不得继承"); return None, findings
    return {"report": rep, "artifact": dict(p_art), "ref": p_ref, "block": prior_block, "pin_map": pri_map, "scope": prior_scope, "raw": verified_raw, "verified": ver, "pins": p_pins}, []

def _check_prior_inputs(
    root: Path, kind: str, mode: str, artifact: Mapping[str, Any], block: Mapping[str, Any],
    scope: Mapping[str, Any], cur_map: dict[tuple[str, str], dict[str, Any]] | None,
    baseline_block: Mapping[str, Any] | None, prev_revs: list[int], prior_report: Any,
    prior_raw: bytes | None, prior_reader: Callable[[str], bytes] | None, *,
    prior_chain: Mapping[int, Mapping[str, Any]] | None = None, prior_facts: Mapping[str, Any] | None = None,
    prior_trusted_exec_sha256: str | None = None, prior_author_channel: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, Any]], list[tuple[str, str]], dict[tuple[str, str], str]]:
    findings: list[dict[str, str]] = []
    node, mid_cache, p_rev = None, {}, None
    if prior_report is not None:
        if mode != "delta": _stale(findings, "/input/prior", "非 delta 模式不得绑定前报继承")
        p_art = (prior_report.get("input") or {}).get("artifact") if isinstance(prior_report, Mapping) and isinstance(prior_report.get("input"), Mapping) else None
        p_rev = p_art.get("rev") if isinstance(p_art, Mapping) else None
        if not isinstance(p_art, Mapping) or p_art.get("kind") != artifact["kind"] or p_art.get("id") != artifact["id"] or not isinstance(p_rev, int) or isinstance(p_rev, bool) or p_rev < 1 or p_rev >= artifact["rev"] or (prev_revs and p_rev not in prev_revs):
            _stale(findings, "/input/prior/artifact", f"前报绑定与当前候选 ({artifact['kind']},{artifact['id']},rev{artifact['rev']}) 不兼容")
        elif not findings:
            node, n_f = _verify_prior_node(root, kind, artifact["id"], p_rev, prior_report, prior_raw, prior_reader, prev_revs, prior_chain, {}, mid_cache, facts=prior_facts, trusted_exec_sha256=prior_trusted_exec_sha256, author_channel=prior_author_channel)
            findings.extend(n_f)
    base_pin_map = None
    if baseline_block is not None and prev_revs:
        if node is not None and p_rev == max(prev_revs): base_pin_map = node["pin_map"]
        else:
            bp_probs: list[dict[str, str]] = []
            prev_of_base = _block_for(root, kind, artifact["id"], max(prev_revs) - 1) if (kind == "arch" and max(prev_revs) > 1) else None
            _, b_pins = _doc_scope_pins(root, kind, baseline_block, prev_of_base, bp_probs)
            base_pin_map = _verified_pin_map(root, b_pins, b_pins, bp_probs, "/input/pins") if not bp_probs else None
    base_pins_eq = _pins_equivalent(root, kind, block, cur_map, base_pin_map) if baseline_block is not None else False
    pins_eq = bool(node is not None and not findings and _pins_equivalent(root, kind, block, cur_map, node["pin_map"]))
    curr_d, base_d = _item_digests(kind, block), _item_digests(kind, baseline_block)
    prior_clear = {(it["field"], it["key"]) for it in node["verified"]["items"] if it.get("status") == "covered" and it.get("verdict") == "clear"} if node is not None else set()
    prior_sha = sha256_hex(canonical_bytes(node["report"])) if node is not None else ""
    rec_sha = (node["ref"] or {}).get("sha256", "") if node is not None and isinstance(node["ref"], Mapping) else ""
    smap = node["verified"]["shard_sha_by_pair"] if node is not None else {}
    inherited, delta_current, delta_missing = {}, [], {}
    for p in doc_review.scope_pairs(scope):
        unchanged = mode == "delta" and baseline_block is not None and bool(curr_d.get(p)) and curr_d.get(p) == base_d.get(p) and base_pins_eq
        if not unchanged: delta_current.append(p); continue
        if node is not None and not findings and p in prior_clear and _hops_preserve_item(root, kind, artifact["id"], p_rev, artifact["rev"], prev_revs, node["block"], node["pin_map"], block, cur_map, p, mid_cache):
            inherited[p] = {"field": p[0], "key": p[1], "status": "covered", "source": "inherited", "verdict": "clear", "reason": "unchanged_inherited_from_verified_prior", "inherited_from": {"report_sha256": prior_sha, "receipt_sha256": rec_sha, "shard_sha256": smap.get(p, ""), "artifact_rev": node["artifact"]["rev"], "artifact_sha256": node["artifact"]["sha256"], "item_digest": curr_d[p]}}
        else:
            delta_missing[p] = "missing_prior_report" if prior_report is None else ("prior_evidence_stale" if (findings or node is None) else ("prior_item_not_clear" if p not in prior_clear else "prior_chain_changed_intermediate"))
    pcheck = {"supplied": prior_report is not None, "ok": not findings, "receipt_verified": node is not None and not findings, "findings": findings, "pins_equivalent": pins_eq, "prior_artifact": node["artifact"] if node is not None else None, "prior_scope": node["scope"] if node is not None else None, "prior_raw": node["raw"] if node is not None else None}
    return pcheck, inherited, delta_current, delta_missing

def document_receipt_inputs(
    root: str | Path, artifact_type: str, artifact_path: str, raw: bytes, *,
    prior_report: Any = None, prior_artifact_raw: bytes | None = None, prior_file_reader: Callable[[str], bytes] | None = None,
    prior_chain: Mapping[int, Mapping[str, Any]] | None = None, prior_facts: Mapping[str, Any] | None = None,
    prior_trusted_exec_sha256: str | None = None, prior_author_channel: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """生产与消费重放共用的权威候选身份、scope/pins、三类分流、上游材料、机器事实与前报核对边界（DRW-0056/T02）。"""
    root_path, rel_path = Path(root), artifact_path.replace("\\", "/")
    if artifact_type not in ("prd", "arch", "drawing", "milestones"):
        return {"ok": False, "code": "E_FIELD_OUT_OF_RANGE", "findings": [_finding("E_FIELD_OUT_OF_RANGE", "/type", f"非文档评审类型: {artifact_type!r}")]}
    try: text = raw.decode("utf-8")
    except UnicodeError as exc:
        return {"ok": False, "code": "E_TYPE_MISMATCH", "findings": [_finding("E_TYPE_MISMATCH", "/artifact", f"候选字节不是 UTF-8: {exc}")]}
    block, parse_probs = _parse_doc_block(artifact_type, rel_path, text)
    if block is None or parse_probs:
        probs = parse_probs or [_finding("E_FIELD_MISSING", "/artifact", "候选文件缺少可解析机器块")]
        return {"ok": False, "code": probs[0]["code"], "findings": probs}
    if artifact_type == "drawing" and block.get("schema") == drawing_registry.ARTIFACT_SCHEMA:
        return {"ok": False, "code": "E_REVIEW_RECORD_STALE", "findings": [_finding("E_REVIEW_RECORD_STALE", "/artifact", "图纸注册 JSON 投影不能作为受评正文候选")]}
    try: machine = review_model.candidate_axes(root_path, artifact_type, rel_path, block=block)
    except review_model.AxisError as exc:
        return {"ok": False, "code": exc.code, "findings": [_finding(exc.code, exc.path, exc.detail)]}
    digest = sha256_hex(raw)
    artifact = {"kind": machine["kind"], "id": machine["artifact_id"], "rev": machine["revision"], "label": rel_path, "path": rel_path, "sha256": digest, "bytes_len": len(raw)}
    prev_revs, fact_findings = list(machine.get("previous_revisions") or ()), []
    baseline_block = _baseline_block_for(root_path, artifact_type, artifact["id"], max(prev_revs)) if prev_revs else None
    if prev_revs:
        if baseline_block is None:
            fact_findings.append(_facts_problem(f"{artifact_type}/{artifact['id']}.rev{max(prev_revs)}", f"已注册前版 rev{max(prev_revs)} 机器块不可读：delta 范围与影响面算不出"))
        elif artifact_type != "milestones":
            b_probs: list[dict[str, str]] = []
            _verify_prior_identity(root_path, artifact_type, {"id": artifact["id"], "path": rel_path}, max(prev_revs), baseline_block, b_probs)
            if b_probs: fact_findings.append(_facts_problem(f"{artifact_type}/{artifact['id']}.rev{max(prev_revs)}", b_probs[0]["message"]))
    scope, pins = _doc_scope_pins(root_path, artifact_type, block, baseline_block, fact_findings)
    present_kinds = {p.get("kind") for p in pins if isinstance(p, Mapping)}
    for rk in {"prd": (), "arch": ("prd",), "drawing": ("prd", "arch"), "milestones": ("prd",)}[artifact_type]:
        if rk not in present_kinds: fact_findings.append(_finding("E_FIELD_MISSING", "/input/pins", f"{artifact_type} 候选缺少必需上游 {rk} pin"))
    cur_pin_map = _verified_pin_map(root_path, pins, pins, fact_findings, "/input/pins")
    prior_check, inherited, delta_current, delta_missing = _check_prior_inputs(root_path, artifact_type, machine["mode"], artifact, block, scope, cur_pin_map, baseline_block, prev_revs, prior_report, prior_artifact_raw, prior_file_reader, prior_chain=prior_chain, prior_facts=prior_facts, prior_trusted_exec_sha256=prior_trusted_exec_sha256, prior_author_channel=prior_author_channel)
    facts: dict[str, Any] = {}
    if artifact_type == "prd":
        if machine["mode"] == "baseline":
            cands, probs = prd_omission_candidates(root_path) if (root_path / PLAN_PATH).exists() else _prd_reqdiscuss_omissions(root_path, block)
            facts["omissions"] = cands; fact_findings.extend(probs)
        else:
            facts["level"] = review_rubric.delta_level(machine["stage"])
            diff_info = slice_digest.impact_report(dict(baseline_block), dict(block)) if isinstance(baseline_block, Mapping) else {"req_refs": [], "ac_refs": []}
            if (root_path / PLAN_PATH).exists():
                imp = prd_delta_impact(root_path, diff_info["req_refs"], (), facts["level"])
                fact_findings.extend(imp.get("problems") or ()); facts["impact"] = {k: v for k, v in imp.items() if k != "problems"}
            else: facts["impact"] = {}
    elif artifact_type == "arch":
        prd_pin = next((p for p in pins if p.get("kind") == "prd"), {})
        prd_b = _prd_machine(root_path, prd_pin["id"], prd_pin["rev"]) if isinstance(prd_pin.get("id"), str) and isinstance(prd_pin.get("rev"), int) else None
        if prd_b is None: fact_findings.append(_facts_problem("prd/", f"已注册 PRD {prd_pin.get('id')} rev{prd_pin.get('rev')} 读不到：ARCH 候选集算不出"))
        d_blocks, d_probs = _latest_drawings(root_path); fact_findings.extend(d_probs)
        facts["candidates"] = arch_omission_candidates(prd_b or {}, block, d_blocks)
    elif artifact_type == "drawing":
        arch_pin = next((p for p in pins if p.get("kind") == "arch"), {})
        facts["ac_refs"] = drawing_ac_refs(block)
        arch_b = _arch_block(root_path, arch_pin["id"], arch_pin["rev"]) if isinstance(arch_pin.get("id"), str) and isinstance(arch_pin.get("rev"), int) else None
        if arch_b is None: fact_findings.append(_facts_problem("arch/", f"已注册 ARCH {arch_pin.get('id')} rev{arch_pin.get('rev')} 读不到：图纸四问不可核"))
        facts["arch"] = arch_b
    elif artifact_type == "milestones" and machine["mode"] == "delta":
        ts = milestone_to_state_from_root(root_path); facts["to_state"] = ts; fact_findings.extend(ts.get("problems") or ())
    up_mats, up_excerpts = _upstream_material_excerpts(root_path, pins, scope, block, fact_findings)
    all_findings = list(prior_check["findings"]) + fact_findings
    return {
        "ok": not all_findings, "code": all_findings[0]["code"] if all_findings else "",
        "findings": all_findings, "artifact": artifact, "axes": machine, "block": block,
        "scope": scope, "pins": pins, "materials": {rel_path: digest, **up_mats}, "materials_text": {rel_path: text},
        "upstream_excerpts": up_excerpts, "machine_facts": facts, "item_digests": _item_digests(artifact_type, block),
        "previous_item_digests": _item_digests(artifact_type, baseline_block), "prior_check": prior_check,
        "inherited": inherited, "delta_current": delta_current, "delta_missing": delta_missing,
    }
