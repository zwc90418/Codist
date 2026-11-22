"""评审输入绑定、coverage 与 stale（REQ-129 / AC-154，DRW-0016/T09）。

**一处判定**（``review_checks#bind_inputs``）：报告声明的 ``input`` 只是**被复核的
声明**。本模块做三件事，缺一即拒：

1. **绑定字节**：``input.artifact`` 的 ``{kind,id,rev}`` 必须能在
   :mod:`codist.review_store` 里读到**已注册产物**，且 ``sha256`` / ``bytes_len``
   与当前注册字节一致；上游 ``input.pins`` 的 ``(kind,id,rev,hash)`` 必须是
   **当前**那一版；``input.rubric`` 与 ``input.materials``（材料清单哈希）必须写全。
   只绑路径不绑字节不算绑定。
2. **stale 是结论作废**：任一哈希与当前注册版本不符 → ``stale=True`` 且按
   ``E_REVIEW_RECORD_STALE``（``severity=block``）拒——**不得降级成 warning**。
3. **coverage 对 scope 逐项核**：``scope`` 的锚点 / REQ / AC / task 必须被报告
   ``coverage`` 覆盖；不用报告自己的 coverage 自证，缺 ``scope`` 直接拒（fail-closed）。

返回形状固定为::

    {"ok": bool, "stale": bool, "code": str, "findings": [...],
     "input": {...} | None, "coverage": {...} | None}

``ok`` 只在「无 findings 且不 stale」时为真。函数是纯读（不写盘、不取墙钟），
可被 ``review.py`` / ``dispatch.py`` / ``prd_registration.py`` / ``closure.py``
直接 import；CLI 层不得再写第二份判定。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import (
    arch_schema, closure_model, drawing_parse, drawing_registry, review_debt,
    review_model, review_rubric, review_schema, review_store, slice_digest,
)
from .canonical import sha256_hex
from .ledger_store import Ledger
from .milestones import PLAN_PATH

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
        return None, [_finding(
            "E_FIELD_MISSING", "/scope",
            "缺 scope（锚点/REQ/AC/task）：coverage 无从逐项核对；"
            "不拿报告里的 coverage 自证覆盖",
        )]
    view: dict[str, list[str]] = {}
    problems: list[dict[str, str]] = []
    for field in review_schema.COVERAGE_FIELDS:
        if field not in scope:
            view[field] = []
            continue
        items = scope[field]
        if items is None or not isinstance(items, list):
            problems.append(_finding(
                "E_TYPE_MISMATCH", f"/scope/{field}",
                f"scope.{field} 必须是字符串数组（显式 null 不是空范围，没有也写 []）",
            ))
            view[field] = []
            continue
        bad = [
            item for item in items
            if not isinstance(item, str) or not item.strip()
        ]
        if bad:
            problems.append(_finding(
                "E_TYPE_MISMATCH", f"/scope/{field}",
                f"scope.{field} 含非字符串/空项 {bad!r}：不可核范围不能静默丢弃",
            ))
        view[field] = [
            item for item in items if isinstance(item, str) and item.strip()
        ]
    return view, problems

def _coverage_view(value: Any) -> dict[str, list[str]]:
    coverage = value if isinstance(value, Mapping) else {}
    return {
        field: [
            item for item in (coverage.get(field) or []) if isinstance(item, str)
        ]
        for field in review_schema.COVERAGE_FIELDS
    }

def _stale(findings: list[dict[str, str]], path: str, message: str) -> None:
    findings.append(_finding("E_REVIEW_RECORD_STALE", path, message))

def _check_artifact(
    root: str | Path, artifact: Any, findings: list[dict[str, str]]
) -> dict[str, Any] | None:
    """制品字节绑定：读已注册产物，核 sha256 与 bytes_len。"""
    if not isinstance(artifact, Mapping):
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/artifact",
            "input.artifact 必须是 {kind,id,rev,label,sha256,bytes_len,path}",
        ))
        return None
    required = ("kind", "id", "rev", "sha256", "bytes_len")
    missing = [key for key in required if key not in artifact]
    if missing:
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/artifact",
            f"input.artifact 缺 {missing}：没有字节哈希的报告不得进入放行路径（AC-154/c1）",
        ))
        return None
    try:
        current = review_store.read_registered(
            root, artifact["kind"], artifact["id"], artifact["rev"],
        )
    except review_store.StoreError as exc:
        _stale(
            findings, exc.path,
            f"{exc.detail}；读不到已注册字节就判不了是否 stale，结论作废",
        )
        return None
    if current["sha256"] != artifact["sha256"]:
        _stale(
            findings, "/input/artifact/sha256",
            f"评审后制品字节改了：报告绑定 sha256={artifact['sha256']}，"
            f"当前 {current['label']} 是 {current['sha256']}；结论作废、必须重审（AC-154/c2）",
        )
    elif current["bytes_len"] != artifact["bytes_len"]:
        _stale(
            findings, "/input/artifact/bytes_len",
            f"报告绑定 bytes_len={artifact['bytes_len']}，当前 {current['label']} 是 "
            f"{current['bytes_len']}：同哈希不同长度不成立，按 stale 处理",
        )
    return current

#: 有账本注册事件的制品 kind；其余 kind（如 milestones）没有 ``*_hash`` 事件口径。
_EVENT_KINDS = ("prd", "arch", "drawing")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")

def _event_registrations(
    root: str | Path, kind: str, artifact_id: str,
    *, events: Iterable[Mapping[str, Any]] | None = None,
) -> dict[int, str]:
    """从**已验证账本**取 ``(kind,id)`` 的注册事实：``revision → 内容哈希``。

    注册表（``*/REGISTRY.json``）是投影，不能单独证明一个版本已注册：没有对应
    ``prd.registered`` / ``arch.registered`` / ``drawing.validated`` 事件的“版本”
    只是文件与投影互证。同一 revision 出现两个不同 hash 时按注册事实矛盾拒
    （不可静默按最后一条取胜，否则差集/上游 pin 都可以被造出来）。

    读取/形状问题统一抛 :class:`review_store.StoreError`（码在既有码表里），由调用方
    转成 findings。
    """
    event_type = review_store._EVENT_TYPE.get(kind)
    id_key = review_store._ID_KEY.get(kind)
    hash_key = review_store._HASH_KEY.get(kind)
    if event_type is None or id_key is None or hash_key is None:
        raise review_store.StoreError(
            "E_FIELD_OUT_OF_RANGE", f"{kind} 没有账本注册事件口径", path="/input/pins",
        )
    try:
        if events is None:
            events = Ledger(Path(root)).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise review_store.StoreError(
            "E_FIELD_MISSING",
            f"账本不可读/不可验证（{type(exc).__name__}: {exc}）：注册事实无从确认",
            path="/input/pins",
        ) from exc
    facts: dict[int, str] = {}
    for event in events:
        if event.get("type") != event_type:
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping) or payload.get(id_key) != artifact_id:
            continue
        revision = payload.get("revision")
        digest = payload.get(hash_key)
        if (
            not isinstance(revision, int) or isinstance(revision, bool)
            or revision < 1
        ):
            raise review_store.StoreError(
                "E_FIELD_MISSING",
                f"账本 {event_type} 的 revision 不合法：{revision!r}",
                path="/input/pins",
            )
        if not isinstance(digest, str) or _HEX64.fullmatch(digest) is None:
            raise review_store.StoreError(
                "E_FIELD_MISSING",
                f"账本 {event_type} 缺 64 位 {hash_key}：注册事实不可核",
                path="/input/pins",
            )
        if revision in facts and facts[revision] != digest:
            raise review_store.StoreError(
                "E_FIELD_MISSING",
                f"账本 {event_type} 对 {artifact_id} rev{revision} 有冲突哈希"
                f"（{facts[revision]} 与 {digest}）：注册事实矛盾",
                path="/input/pins",
            )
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
    """被评制品的内容也要从注册事实复核：**不能**用当前文件字节自证。

    否则“改快照 → 同步改报告里的字节哈希 → 删掉被改坏的上游 pin”就能绕过 stale：
    必需 pin 集合是从当前文件读的，必须先把当前文件钉回注册内容。被评制品自己也要
    过同一份**事件冲突**检查：同一 revision 两条不同哈希不能按最后一条静默取胜。
    """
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
    """绑定输入、判 stale、核 coverage；返回固定结构（不抛异常给调用方）。

    ``scope`` 必须给出（``{anchors, req_refs, ac_refs, tasks}``）：没有 scope 就
    无从逐项核对，按 fail-closed 拒——**不允许**拿报告里的 coverage 自证。
    """
    findings: list[dict[str, str]] = []
    stale = False
    result: dict[str, Any] = {
        "ok": False, "stale": False, "code": "", "findings": findings,
        "input": None, "coverage": None,
    }
    # ① 报告必须是 @2，且自己先过一遍同一份上限/形状（@1 在这里就被拒）。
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
        findings.append(_finding(
            "E_FIELD_MISSING", "/scope",
            "scope 四个面全空：coverage 无从逐项核对；"
            "不拿报告里的 coverage 自证覆盖",
        ))
        result["code"] = findings[0]["code"]
        return result
    # ② 绑定字节 + stale + 上游 pin 完整性 + 材料。
    input_value = report["input"]
    if input_value["rubric"] != review_schema.RUBRIC:
        findings.append(_finding(
            "E_FIELD_OUT_OF_RANGE", "/input/rubric",
            f"rubric 版本必须是 {review_schema.RUBRIC}，实际 {input_value['rubric']!r}："
            "rubric 也是输入，不能只信报告声明",
        ))
    current = _check_artifact(root, input_value["artifact"], findings)
    if current is not None:
        _check_artifact_content(root, input_value["artifact"], findings)
    for required in _required_pins(root, input_value["artifact"], findings, pins=input_value["pins"]):
        _required_pin_missing(required, input_value["pins"], findings)
    _check_pins(root, input_value["pins"], findings, artifact={k: input_value["artifact"].get(k) for k in ("kind", "id", "rev", "path")} if isinstance(input_value.get("artifact"), Mapping) else None)
    _check_materials(root, input_value["materials"], findings)
    # ③ coverage 对 scope 逐项核。
    coverage = _coverage_view(report["coverage"])
    _check_coverage(scope_view, coverage, findings)
    stale = any(item["code"] == "E_REVIEW_RECORD_STALE" for item in findings)
    result.update({
        "ok": not findings and not stale,
        "stale": stale,
        "code": findings[0]["code"] if findings else "",
        "input": report["input"],
        "coverage": coverage,
    })
    return result

# --------------------------------------------------------------------------- #
# T10/T11：评审题面需要的机器事实（REQ-132…REQ-136）
#
# 分工只有一处：**机器事实**（档位、影响面、候选集、to_state 可证性）在这里从
# 注册表/账本/计划读出来；**题面判定**（六问/双线/四反模式/四问、码与 fix）全在
# :mod:`codist.review_rubric`，本模块不写第二份码表，也不重新解释题面。
# 所有读取都是只读；不取墙钟（时钟由调用方注入，本层根本不用时钟）。
# --------------------------------------------------------------------------- #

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
    """每张图纸的**最新**已注册快照 + 读取缺口。

    最新版本以**账本**的 ``drawing.validated`` 为准：注册投影落后（同 id 只保留旧
    rev、或最新 rev 的快照缺失）都会缩小影响面，因此一律 ``E_RUBRIC_FACTS_UNREADABLE``；
    读不到时**不**返回空集合当事实。
    """
    try:
        entries = drawing_registry.load_registry(Path(root))
    except (RuntimeError, OSError, ValueError) as exc:
        return [], [_facts_problem(
            "drawings/REGISTRY.json",
            f"图纸注册表读不了（{type(exc).__name__}: {exc}）："
            "影响面与 ARCH 候选集算不出，不得按“没有图纸”放行",
        )]
    problems: list[dict[str, str]] = []
    registered: dict[str, int] = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            problems.append(_facts_problem(
                "drawings/REGISTRY.json", f"注册条目不是对象：{entry!r}",
            ))
            continue
        drawing_id, revision = entry.get("drawing_id"), entry.get("revision")
        if (
            not isinstance(drawing_id, str) or not drawing_id
            or not isinstance(revision, int) or isinstance(revision, bool)
        ):
            problems.append(_facts_problem(
                "drawings/REGISTRY.json",
                f"注册条目形状坏（drawing_id/revision）：{entry!r}",
            ))
            continue
        if revision > registered.get(drawing_id, -1):
            registered[drawing_id] = revision
    # 账本的 drawing.validated 是“已注册过哪一版”的事实：按它确定每张图纸的最新 rev，
    # 再要求注册投影与之一致（否则旧 rev 会掩盖新 rev 的缺失）。
    try:
        events = Ledger(Path(root)).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        problems.append(_facts_problem(
            "ledger/",
            f"账本读不了（{type(exc).__name__}: {exc}）：图纸最新版本无法与 "
            "drawing.validated 核对，影响面不可信",
        ))
        events = []
    validated: dict[str, int] = {}
    for event in events:
        if event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        drawing_id, revision = payload.get("drawing_id"), payload.get("revision")
        if (
            isinstance(drawing_id, str) and drawing_id
            and isinstance(revision, int) and not isinstance(revision, bool)
            and revision > validated.get(drawing_id, -1)
        ):
            validated[drawing_id] = revision
    for drawing_id, revision in sorted(validated.items()):
        projected = registered.get(drawing_id)
        if projected is None:
            problems.append(_facts_problem(
                "drawings/REGISTRY.json",
                f"账本有 {drawing_id} rev{revision} 的 drawing.validated，"
                "但注册表没有它的任何已注册版本：影响面会被缩小",
            ))
        elif projected != revision:
            problems.append(_facts_problem(
                "drawings/REGISTRY.json",
                f"{drawing_id} 账本最新是 rev{revision}，注册投影最新却是 rev{projected}："
                "注册投影落后/不一致，影响面会被旧版掩盖",
            ))
    blocks: list[dict[str, Any]] = []
    for drawing_id, revision in sorted(registered.items()):
        label = f"drawings/{drawing_id}.rev{revision}.json"
        data = _read_json(Path(root) / label)
        if data is None:
            problems.append(_facts_problem(
                label,
                f"已注册图纸 {drawing_id} rev{revision} 的快照读不了/不是对象："
                "影响面不能漏算，候选集也不能缺项",
            ))
            continue
        blocks.append(data)
    return blocks, problems

# --------------------------------------------------------------------------- #
# 证据解析（委托 review_rubric 的唯一实现）
# --------------------------------------------------------------------------- #

def evidence_refs(items: Any) -> dict[str, list[str]]:
    """把 finding 的 ``evidence`` 解析成锚点/REQ/AC/task 引用。

    **解析器只有一份**（``review_rubric.parse_evidence``）：本函数只是 service 层
    的稳定入口，供 CLI / 门 / 测试共用，避免出现第二套证据格式。
    """
    return review_rubric.parse_evidence(items)

def evidence_problems(
    report: Any, allowed: Iterable[str] = ("anchor", "req"),
) -> list[dict[str, str]]:
    """报告里每条 finding 的证据是否可解析；返回评审域 findings（空表即通过）。"""
    problems: list[dict[str, str]] = []
    items = report.get("findings") if isinstance(report, Mapping) else None
    if not isinstance(items, list):
        return problems
    for index, item in enumerate(items):
        if not isinstance(item, Mapping):
            continue
        review_rubric.check_evidence(
            problems, f"/findings/{index}/evidence", item.get("evidence"), allowed,
        )
    return problems

def _candidate_reqs(candidates: Iterable[Any]) -> list[str]:
    result: set[str] = set()
    for item in candidates or ():
        value = item.get("req") if isinstance(item, Mapping) else item
        if isinstance(value, str) and review_rubric.is_req_id(value):
            result.add(value.strip())
    return sorted(result)

# --------------------------------------------------------------------------- #
# PRD：baseline 候选集、delta 档位与影响面
# --------------------------------------------------------------------------- #

def prd_omission_candidates(
    root: str | Path,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """机器候选集 + 读取缺口：锚点判 ``prd`` 但注册 PRD 里没有对应 REQ。

    读的是 ``reqdiscuss/<project>/coverage.json``（锚点判定）与**已注册** PRD 快照
    （``prd/<id>.rev<n>.json`` 的 ``machine``）；不猜、不凭模型生成。读不到事实时
    返回缺口（``E_RUBRIC_FACTS_UNREADABLE``），不把“读失败”当成“没有候选”。
    """
    pin = _plan_pin(_plan(root), "prd")
    if pin is None:
        return [], [_facts_problem(
            str(PLAN_PATH),
            "计划缺 prd pin：读不到已注册 PRD，候选集算不出（不能按没有遗漏放行）",
        )]
    machine = _prd_machine(root, *pin)
    if machine is None:
        return [], [_facts_problem(
            f"prd/{pin[0]}.rev{pin[1]}.json",
            f"已注册 PRD {pin[0]} rev{pin[1]} 读不到：候选集算不出",
        )]
    existing = {
        item.get("req_id") for item in machine.get("requirements") or []
        if isinstance(item, Mapping) and isinstance(item.get("req_id"), str)
    }
    candidates: list[dict[str, Any]] = []
    problems: list[dict[str, str]] = []
    for path in sorted((Path(root) / "reqdiscuss").glob("*/coverage.json")):
        data = _read_json(path)
        if data is None:
            problems.append(_facts_problem(
                path.relative_to(Path(root)).as_posix(),
                "锚点判定文件读不了：覆盖判定不可核，候选集缺项",
            ))
            continue
        anchors = data.get("anchors")
        if not isinstance(anchors, Mapping):
            problems.append(_facts_problem(
                path.relative_to(Path(root)).as_posix(),
                "锚点判定文件缺 anchors 对象：候选集不可核",
            ))
            continue
        for anchor, entry in sorted(anchors.items()):
            if not isinstance(entry, Mapping) or entry.get("verdict") != "prd":
                continue
            target = entry.get("target")
            if not isinstance(target, str) or not review_rubric.is_req_id(target):
                continue
            if target in existing:
                continue
            candidates.append({
                "kind": "prd_anchor_without_req",
                "anchor": anchor,
                "req": target,
                "detail": f"锚点判为 prd ⇒ {target}，但注册 PRD 里没有这条 REQ",
            })
    return candidates, problems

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
    """delta 的影响面：影响的图纸 / 里程碑 / ARCH 组件与已实现代码。

    全部从**注册事实**读：已注册图纸快照的 ``scope.req_refs``、计划的
    ``requirement_milestone``、已注册 ARCH 的 ``components[].req_refs``。
    读不到事实时把缺口放进 ``problems``（``E_RUBRIC_FACTS_UNREADABLE``）：
    读取失败不得被解释成“没有影响”。
    """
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
            problems.append(_facts_problem(
                "drawings/",
                f"图纸快照缺 drawing_id 或 scope.req_refs：{block!r} 的影响面不可核",
            ))
            continue
        for req in sorted(targets & {item for item in refs if isinstance(item, str)}):
            drawing_for_req.setdefault(req, []).append(drawing_id)
    drawings = sorted({item for values in drawing_for_req.values() for item in values})
    plan = _plan(root)
    if not plan:
        problems.append(_facts_problem(
            str(PLAN_PATH),
            "计划读不了：里程碑影响面与 ARCH pin 算不出",
        ))
    else:
        for key in ("prd", "arch"):
            if _plan_pin(plan, key) is None:
                problems.append(_facts_problem(
                    str(PLAN_PATH),
                    f"计划缺 {key} pin（或形状坏）：下游影响面不完整，不能按无影响判",
                ))
        if not isinstance(plan.get("milestones"), list):
            problems.append(_facts_problem(
                str(PLAN_PATH),
                "计划缺 milestones 数组：里程碑影响面不可核",
            ))
    mapping = plan.get("requirement_milestone")
    if plan and not isinstance(mapping, Mapping):
        problems.append(_facts_problem(
            str(PLAN_PATH),
            "计划缺 requirement_milestone 对象：里程碑影响面算不出",
        ))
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
            problems.append(_facts_problem(
                f"arch/{pin[0]}.rev{pin[1]}.md",
                f"已注册 ARCH {pin[0]} rev{pin[1]} 读不到：组件影响面算不出",
            ))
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

# --------------------------------------------------------------------------- #
# ARCH：四类遗漏候选（机器先算）
# --------------------------------------------------------------------------- #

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

def arch_omission_candidates(
    prd_block: Any, arch_block: Any, drawings: Iterable[Any] = (),
) -> list[dict[str, Any]]:
    """ARCH 的四类遗漏候选：REQ 无组件 / 组件无层 / 技术项缺决定 / 入口无生产者。"""
    candidates: list[dict[str, Any]] = []
    prd_block = prd_block if isinstance(prd_block, Mapping) else {}
    arch_block = arch_block if isinstance(arch_block, Mapping) else {}
    req_ids = sorted({
        item.get("req_id") for item in prd_block.get("requirements") or []
        if isinstance(item, Mapping) and isinstance(item.get("req_id"), str)
    })
    components = [
        item for item in arch_block.get("components") or [] if isinstance(item, Mapping)
    ]
    covered: set[str] = set()
    for component in components:
        for req in component.get("req_refs") or []:
            if isinstance(req, str):
                covered.add(req)
    for req in req_ids:
        if req not in covered:
            candidates.append({
                "kind": "req_without_component",
                "subject": req,
                "detail": f"{req} 没有被任何 ARCH 组件承载",
            })
    modules = [
        item for item in arch_block.get("modules") or [] if isinstance(item, Mapping)
    ]
    served = {module.get("component") for module in modules}
    for component in components:
        identifier = component.get("id")
        if isinstance(identifier, str) and identifier not in served:
            candidates.append({
                "kind": "component_without_layer",
                "subject": identifier,
                "detail": f"组件 {identifier} 没有任何模块落层（无层归属）",
            })
    for item in arch_block.get("technology") or []:
        if not isinstance(item, Mapping) or item.get("na") is True:
            continue
        decision = item.get("decision")
        point = item.get("point")
        if isinstance(point, str) and (
            not isinstance(decision, str) or not decision.strip()
        ):
            candidates.append({
                "kind": "tech_without_decision",
                "subject": point,
                "detail": f"技术项 {point} 既没有 decision 也没有 na:true",
            })
    for block in drawings or ():
        if not isinstance(block, Mapping):
            continue
        drawing_id = block.get("drawing_id")
        architecture = block.get("architecture")
        entrypoints = (
            architecture.get("entrypoints") if isinstance(architecture, Mapping) else None
        )
        for entry in entrypoints or []:
            if not isinstance(entry, Mapping):
                continue
            if entry.get("kind") not in (None, "cli"):
                continue
            module = _entry_module(entry.get("invoke"))
            if module is None or _produced(block, module):
                continue
            identifier = entry.get("id") if isinstance(entry.get("id"), str) else "?"
            candidates.append({
                "kind": "entrypoint_without_producer",
                "subject": f"{identifier}@{drawing_id}",
                "detail": f"入口 {identifier} 的模块 codist.{module} 没有任务生产",
            })
    return sorted(candidates, key=lambda item: (item["kind"], item["subject"]))

def arch_candidates(root: str | Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """从注册事实算 ARCH 候选集；读不到事实时返回读取缺口（fail-closed）。"""
    plan = _plan(root)
    prd_pin = _plan_pin(plan, "prd")
    arch_pin = _plan_pin(plan, "arch")
    if prd_pin is None or arch_pin is None:
        return [], [review_rubric.finding(
            "E_RUBRIC_FACTS_UNREADABLE", str(PLAN_PATH),
            "计划缺 prd/arch pin：算不出 ARCH 遗漏候选，不得凭模型编造",
        )]
    prd_block = _prd_machine(root, *prd_pin)
    arch_block = _arch_block(root, *arch_pin)
    if prd_block is None or arch_block is None:
        return [], [review_rubric.finding(
            "E_RUBRIC_FACTS_UNREADABLE", "arch/",
            f"已注册 PRD {prd_pin[0]} rev{prd_pin[1]} 或 ARCH {arch_pin[0]} "
            f"rev{arch_pin[1]} 读不到：候选集无法计算",
        )]
    drawings, drawing_problems = _latest_drawings(root)
    if drawing_problems:
        return [], drawing_problems
    candidates = arch_omission_candidates(prd_block, arch_block, drawings)
    return candidates, []

def check_arch_review(root: str | Path, report: Any) -> dict[str, Any]:
    """ARCH 评审的 service 入口：候选集机器先算，双线/判级/fundamental 在 rubric。"""
    candidates, problems = arch_candidates(root)
    result = review_rubric.arch_review(report, candidates)
    result["payload"]["machine_candidates"] = candidates
    return _merge_problems(result, problems)

# --------------------------------------------------------------------------- #
# 里程碑：to_state 可证性（只读评估，不跑 codist.closure check）
# --------------------------------------------------------------------------- #

def milestone_to_state(
    plan: Mapping[str, Any], prd: Any, drawings: Iterable[Any],
    milestone: str | None = None, deferred: Any = None,
) -> dict[str, Any]:
    """``to_state`` 可证性：用 :func:`codist.closure_model.l0_closure` 只读算 gap。

    **不跑** ``codist.closure check``（那会写真实账本，见 DRW-0016 §5）。
    """
    value = milestone if isinstance(milestone, str) and milestone else plan.get("milestone")
    mapping = plan.get("requirement_milestone")
    if not isinstance(value, str) or not value:
        return {
            "provable": False, "milestone": value, "problems": [],
            "gaps": [{"gap": True, "detail": "计划里没有 milestone：to_state 无从证明"}],
            "blocking": [{"gap": True, "detail": "计划里没有 milestone"}],
        }
    if not isinstance(mapping, Mapping):
        return {
            "provable": False, "milestone": value, "problems": [],
            "gaps": [{"gap": True, "detail": "计划缺 requirement_milestone"}],
            "blocking": [{"gap": True, "detail": "计划缺 requirement_milestone"}],
        }
    plan_view = {"milestone": value, "requirement_milestone": mapping}
    try:
        gaps = closure_model.l0_closure(
            plan_view, prd if isinstance(prd, Mapping) else {},
            [item for item in drawings or () if isinstance(item, Mapping)],
            deferred if isinstance(deferred, Mapping) else {},
        )
    except (ValueError, TypeError) as exc:
        return {
            "provable": False, "milestone": value, "problems": [],
            "gaps": [{"gap": True, "detail": f"覆盖评估失败：{exc}"}],
            "blocking": [{"gap": True, "detail": f"覆盖评估失败：{exc}"}],
        }
    blocking = [item for item in gaps if item.get("gap")]
    return {
        "provable": not blocking,
        "milestone": value,
        "gaps": gaps,
        "blocking": blocking,
        "problems": [],
    }

def _unprovable(
    problems: Iterable[Mapping[str, Any]], milestone: str | None,
) -> dict[str, Any]:
    """事实读不到时的统一形状：``problems`` 保留结构化码/路径/fix，gap 只是投影。"""
    items = [dict(item) for item in problems if isinstance(item, Mapping)]
    gaps = [
        {"gap": True, "detail": str(item.get("message", ""))} for item in items
    ]
    return {
        "provable": False, "milestone": milestone,
        "gaps": gaps, "blocking": gaps, "problems": items,
    }

def milestone_to_state_from_root(
    root: str | Path, milestone: str | None = None,
) -> dict[str, Any]:
    """从注册事实（计划 + 已注册 PRD 快照 + 已注册图纸快照）算 to_state 可证性。"""
    plan = _plan(root)
    if not plan:
        return _unprovable([_facts_problem(
            str(PLAN_PATH), "计划读不了：to_state 无从证明",
        )], milestone)
    pin = _plan_pin(plan, "prd")
    if pin is None:
        return _unprovable([_facts_problem(
            str(PLAN_PATH), "计划缺 prd pin：读不到已注册 PRD",
        )], milestone)
    if not isinstance(plan.get("requirement_milestone"), Mapping):
        return _unprovable([_facts_problem(
            str(PLAN_PATH), "计划缺 requirement_milestone 对象：覆盖评估算不出",
        )], milestone)
    prd_block = _prd_machine(root, *pin)
    if prd_block is None:
        return _unprovable([_facts_problem(
            f"prd/{pin[0]}.rev{pin[1]}.json",
            f"已注册 PRD {pin[0]} rev{pin[1]} 读不到",
        )], milestone)
    drawings, problems = _latest_drawings(root)
    if problems:
        return _unprovable(problems, milestone)
    return milestone_to_state(plan, prd_block, drawings, milestone)

# --------------------------------------------------------------------------- #
# 图纸：scope 的 AC 与四问接线
# --------------------------------------------------------------------------- #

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

# --------------------------------------------------------------------------- #
# P0–P3 三道门（AC-156 / REQ-131）：**一处判定**
#
# 注册门 / 派工门 / 收口门都从这里取结论；``review#gates`` 只做参数与退出码，
# ``dispatch.once`` / ``prd_registration.write_confirmation`` / ``closure.run_cases``
# 直接 import 本函数。谁都不许再写第二份 severity 判定：
# 档位口径在 :mod:`codist.review_debt` 的 ``SEVERITY_POLICY``，收口判据是
# ``review_debt.closure_gate``，本模块只负责把它们组织成三道门。
# --------------------------------------------------------------------------- #

#: 门判定结果的 schema（只读投影，不落盘）。
GATES_SCHEMA = "codist/review-gates@1"
#: 报告里的“已修”状态写法统一折成 ``closed``；``review_debt.cleared`` 是唯一判据。
_FIXED_STATUSES = frozenset({"resolved", "closed", "fixed", "cleared"})

def _gate_finding(code: str, path: str, message: str) -> dict[str, str]:
    """门判定只返回既有码表里的码（``review_debt.GATE_CODES``）。"""
    if code not in review_debt.GATE_CODES:
        raise ValueError(f"review_checks#gates 不许返回未登记的码：{code}")
    return {"code": code, "severity": "block", "path": path, "message": message}

def _entry_view(item: Any) -> dict[str, Any] | None:
    """把报告 finding / 债务行归一成 ``{severity,status,code,path,message,...}``。

    severity 用 ``review_debt.severity_of``（``P2``/``p2`` 同源），不另立档位。
    """
    if not isinstance(item, Mapping):
        return None
    try:
        severity = review_debt.severity_of(item.get("severity"))
    except ValueError:
        return None
    status = item.get("status")
    status = status if isinstance(status, str) else "open"
    if status in _FIXED_STATUSES:
        status = "closed"
    view: dict[str, Any] = {
        "severity": severity,
        "status": status,
        "code": str(item.get("code") or ""),
        "path": str(item.get("path") or ""),
        "message": str(item.get("message") or item.get("summary") or ""),
        "id": str(item.get("id") or ""),
        "owner": str(item.get("owner") or ""),
        "due": str(item.get("due") or ""),
        "artifact": str(item.get("artifact") or ""),
    }
    waiver = item.get("waiver")
    if isinstance(waiver, Mapping):
        view["waiver"] = dict(waiver)
    return view

def _report_entries(report: Any) -> list[dict[str, Any]]:
    """报告里的 findings 与历史记录里的 issues 都按同一套档位读。"""
    if not isinstance(report, Mapping):
        return []
    entries: list[dict[str, Any]] = []
    for key in ("findings", "issues"):
        value = report.get(key)
        for item in value if isinstance(value, list) else []:
            view = _entry_view(item)
            if view is not None:
                entries.append(view)
    return entries

def _table_entries(root: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for row in review_debt.p2_rows(root):
        view = _entry_view(row)
        if view is not None:
            entries.append(view)
    return entries

def _open(entry: Mapping[str, Any], *, now: str | None = None) -> bool:
    """未清：唯一判据是 :func:`review_debt.cleared`（closed 永真、waived 看有效期）。

    ``argued`` **不在**已清里：argue 只改状态、不改变结论（AC-162/c2）。
    """
    return not review_debt.cleared(entry, now=now)

def _blocking(
    entries: Iterable[Mapping[str, Any]], gate: str, *, now: str | None = None,
) -> list[dict[str, Any]]:
    return [
        dict(entry) for entry in entries
        if _open(entry, now=now) and review_debt.gate_effects(str(entry["severity"]))[gate]
    ]

def _ids(entries: Iterable[Mapping[str, Any]]) -> str:
    return "、".join(
        str(entry.get("id") or entry.get("path") or entry.get("code") or "?")
        for entry in entries
    )

def _gate_result(name: str) -> dict[str, Any]:
    return {"gate": name, "verdict": "pass", "findings": [], "blocking": [], "debt": []}

def _debt_rows(
    entries: Iterable[Mapping[str, Any]], *, owner: str, due: str, artifact: str,
    now: str | None = None,
) -> list[dict[str, Any]]:
    """把 P2/P3（以及 fail 时的全部 finding）转成共享债务表的条目。"""
    rows: list[dict[str, Any]] = []
    for entry in entries:
        if not _open(entry, now=now):
            continue
        try:
            row = review_debt.debt_row_from_finding(dict(entry), owner=owner, due=due,
                                                    artifact=artifact)
        except ValueError:
            continue
        rows.append(row)
    return rows

def gates(
    root: str | Path,
    *,
    report: Any = None,
    findings: Any = None,
    conclusion: str | None = None,
    artifact: Any = None,
    required_pins: Any = None,
    pin_only: bool = False,
    owner: str = "supervisor",
    due: str = "",
    now: str | None = None,
) -> dict[str, Any]:
    """**唯一的门判定**：读同一张 P0–P3 表，产出注册 / 派工 / 收口三处结论。

    输入（都只读）：

    - ``report``：``codist/review@2`` 报告（或历史 ``@1`` 记录，只读兼容）；
    - ``findings`` / ``conclusion``：没有报告时由调用方直接给（argue、债务导入）；
    - ``artifact``：本次注册/收口对象的独立字节与 scope；
    - ``required_pins``：显式必需上游 pin（list）。给了就**不再**读已注册快照
      （``review_store.registered_upstream_pins``）——注册门的前置态里，本次要注册的
      版本还没有快照，读快照会把“先注册再评审、先评审再注册”锁死。pin 的事实来源
      是本次注册的机器块自己声明的上游；
    - ``pin_only``：调用方已证明本次只重钉上游，允许以已核实的 pins 覆盖空 scope。
    - ``root``：共享债务表 ``reviews/P2-DEBT.json`` 与存量债的读取基。

    输出::

        {"schema": ..., "table": {...},
         "registration": {"verdict", "findings", "blocking", "debt", ...},
         "dispatch":     {"verdict", "findings", "blocking", ...},
         "closure":      {"verdict", "findings", "blocking", ...}}

    - **注册门**：``pass`` / ``pass-with-notes``（P2 债带 owner+到期）可注册；
      ``fail`` 或没有结论（缺项）只能登记为债；
    - **派工门**：只认 P0/P1 已清；P2 债不阻塞派工；
    - **收口门**：``review_debt.closure_gate`` 是唯一判据来源；另加存量债归属与
      拆分建议裁决两项（AC-163）。
    """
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
        table_problems.append(_gate_finding(
            "E_REVIEW_DEBT_SHAPE", "/items",
            f"{review_debt.P2_PATH.as_posix()} 存在但形状不成立："
            "读不出来不能当成“没有债务”",
        ))
    elif table_state["present"]:
        table_problems.extend(review_debt.validate_p2(review_debt.p2_document(root_path)))

    # ---------------- 注册门 ----------------
    registration = _gate_result("registration")
    pin_coverage = False
    if isinstance(report, Mapping) and isinstance(artifact, Mapping) and not legacy:
        problems = _artifact_mismatch(report, artifact)
        if problems:
            registration["findings"].extend(problems)
        pin_coverage = _check_claimed_binding(
            root_path, report, artifact, registration["findings"],
            required_pins=required_pins, pin_only=pin_only,
        )
    if legacy:
        registration["findings"].append(_gate_finding(
            "E_FIELD_OUT_OF_RANGE", "/schema",
            f"schema={report.get('schema')} 只读兼容：能读、能查，"
            f"但不得作为注册依据；放行必须用 {review_schema.SCHEMA}（AC-163/c1）",
        ))
    elif isinstance(report, Mapping) and not isinstance(artifact, Mapping):
        # 注册放行必须有**独立**的 artifact/scope：省略它就能拿一份自说自话的报告
        # 过门（虚构 sha256/coverage 无法被盘上事实推翻）。
        registration["findings"].append(_gate_finding(
            "E_FIELD_MISSING", "/artifact",
            "注册门必须提供独立 artifact（含 path/sha256/bytes_len/scope）："
            "没有独立事实就不能核对实际绑定",
        ))
    elif report is None:
        # 注册门必须由**评审报告**驱动：裸 conclusion/findings 只用于债务导入/展示，
        # 不能当注册依据（否则 `gates(conclusion="pass")` 就是一个绕过口）。
        registration["findings"].append(_gate_finding(
            "E_FIELD_MISSING", "/report",
            "没有评审报告：缺项只能登记为债，不得注册",
        ))
    elif conclusion is None:
        registration["findings"].append(_gate_finding(
            "E_FIELD_MISSING", "/conclusion",
            "评审记录缺 conclusion：缺项只能登记为债，不得注册",
        ))
    elif conclusion not in review_schema.PASSING_CONCLUSIONS:
        registration["findings"].append(_gate_finding(
            "E_FIELD_OUT_OF_RANGE", "/conclusion",
            f"conclusion={conclusion!r} 不能注册：fail 只能登记为债",
        ))
    elif isinstance(report, Mapping):
        # 放行依据的**同一份**判据（结论可放行、绑定字节、覆盖 scope、声明独立性、
        # 时点带时区）：门里不再写第二套条件。
        for problem in review_schema.check_release_basis(report):
            if (
                pin_coverage and isinstance(report.get("coverage"), dict)
                and (problem["code"], problem["path"]) == ("E_FIELD_MISSING", "/coverage")
            ):
                continue
            registration["findings"].append(problem)
    blocking = _blocking(combined, "registration", now=now)
    if blocking:
        registration["blocking"] = blocking
        registration["findings"].append(_gate_finding(
            "E_MILESTONE_NOT_READY", "/findings",
            "有未清 P0/P1（" + _ids(blocking) + "）：注册门拒绝；"
            "P0/P1 未清不得注册，只能登记为债",
        ))
    registration["debt"] = _debt_rows(
        combined, owner=owner, due=due,
        artifact=str(artifact.get("label") or "") if isinstance(artifact, Mapping) else "",
        now=now,
    )
    # 计划绑定的降级面（P1 修复）：真实门结果里带 degraded 与带 owner/到期 的 P2 债。
    binding = binding_report(root_path, artifact, owner=owner, due=due or "2026-12-31")
    if isinstance(artifact, Mapping):
        if binding.get("degraded"):
            for row in binding.get("debt") or []:
                if isinstance(row, Mapping):
                    registration["debt"].append(dict(row))
        if binding.get("code"):
            registration["findings"].append(_gate_finding(
                str(binding.get("code") or "E_FIELD_MISSING"), "/binding",
                str(binding.get("message") or "计划绑定不成立"),
            ))
    if registration["findings"]:
        registration["verdict"] = "fail"
    elif registration["debt"] or conclusion == "pass-with-notes":
        registration["verdict"] = "pass-with-notes"
    else:
        registration["verdict"] = "pass"
    if registration["verdict"] == "pass-with-notes":
        unready = [
            row for row in registration["debt"]
            if not row["owner"].strip() or not review_debt.valid_due(row["due"])
        ]
        if unready:
            registration["verdict"] = "fail"
            registration["findings"].append(_gate_finding(
                "E_FIELD_MISSING", "/findings",
                "pass-with-notes 的 P2 债必须带 owner 与到期："
                f"缺项的条目是 {[row['id'] for row in unready]}",
            ))
    if table_problems:
        registration["findings"].extend(table_problems)
        registration["verdict"] = "fail"
    if pin_coverage and registration["verdict"] in review_schema.PASSING_CONCLUSIONS:
        registration["scope_note"] = "pin-only 评审：覆盖对象是 pin 差集，不是 REQ 差集"
    registration["table"] = table_state

    # ---------------- 派工门 ----------------
    dispatch = _gate_result("dispatch")
    if legacy:
        dispatch["findings"].append(_gate_finding(
            "E_FIELD_OUT_OF_RANGE", "/schema",
            f"schema={report.get('schema')} 只读兼容：历史记录不得作为派工依据",
        ))
    open_p0p1 = _blocking(combined, "dispatch", now=now)
    if open_p0p1:
        dispatch["blocking"] = open_p0p1
        dispatch["findings"].append(_gate_finding(
            "E_MILESTONE_NOT_READY", "/findings",
            "有未清 P0/P1（" + _ids(open_p0p1) + "）：派工门拒绝；P2 才不挡派工",
        ))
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
        "schema": GATES_SCHEMA,
        "table": table_state,
        "gate_table": review_debt.gate_table(),
        "registration": registration,
        "dispatch": dispatch,
        "closure": closure,
        "binding": binding,
    }

def _artifact_mismatch(report: Any, artifact: Mapping[str, Any]) -> list[dict[str, str]]:
    """报告绑定的制品必须就是本次注册/收口的制品（身份三项缺一即拒）。"""
    input_value = report.get("input") if isinstance(report, Mapping) else None
    declared = input_value.get("artifact") if isinstance(input_value, Mapping) else None
    if not isinstance(declared, Mapping):
        return [_gate_finding(
            "E_FIELD_MISSING", "/input/artifact",
            "报告缺 input.artifact：注册门无法核对被签对象",
        )]
    mismatch = [
        key for key in ("kind", "id", "rev")
        if key not in artifact or key not in declared
        or declared.get(key) != artifact.get(key)
    ]
    if not mismatch:
        return []
    return [_gate_finding(
        "E_REVIEW_RECORD_STALE", "/input/artifact",
        f"报告绑定的 {mismatch} 缺失或与本次对象不一致："
        "拿别的版本/自说自话的报告注册不成立",
    )]

def _claimed_path(artifact: Mapping[str, Any]) -> str:
    """独立 artifact 的路径：**只**认调用方给的 ``artifact.path``，不回退报告声明。"""
    value = artifact.get("path")
    if isinstance(value, str) and value.strip():
        relative = value.replace("\\", "/")
        if (
            not relative.startswith("/") and ":" not in relative
            and ".." not in relative.split("/")
        ):
            return relative
    return ""

#: 注册门要求独立 artifact 必带的字段；缺任何一个都判不了“签的是哪份字节”。
ARTIFACT_REQUIRED = ("kind", "id", "rev", "path", "sha256", "bytes_len", "scope")

def _check_claimed_binding(
    root: Path, report: Mapping[str, Any], artifact: Mapping[str, Any],
    findings: list[dict[str, str]],
    *,
    required_pins: Any = None,
    pin_only: bool = False,
) -> bool:
    """注册门的**实际绑定**：报告声明要与盘上字节、材料、上游 pin、独立 scope 对得上。

    ``review_schema.check_release_basis`` 只判形状；同版本换内容、虚构 sha256/材料、
    或 coverage 不覆盖实际范围都能过形状。这里复用输入绑定已有的复核器（材料哈希、
    上游 pin、coverage 逐项）并额外把 ``input.artifact`` 的字节哈希钉到目标文件。

    ``required_pins`` 是调用方从**本次要注册的机器块**算出的必需上游集合（注册门的
    前置态）；给了就逐条走 ``_required_pin_missing``，不再读已注册快照——后者对
    尚未注册的新版本读不出来，会把注册与评审互相锁死。没给才保持“读已注册制品”
    的旧路径（已注册版本/历史调用面）。
    返回是否已逐条核实 pin-only 覆盖，供注册门替代 coverage 的非空要求。
    """
    input_value = report.get("input")
    if not isinstance(input_value, Mapping):
        findings.append(_gate_finding(
            "E_FIELD_MISSING", "/input", "报告缺 input：注册门无法核对实际绑定",
        ))
        return False
    missing = [key for key in ARTIFACT_REQUIRED if key not in artifact]
    if missing:
        findings.append(_gate_finding(
            "E_FIELD_MISSING", "/artifact",
            f"独立 artifact 缺 {missing}：注册门要求 "
            f"{list(ARTIFACT_REQUIRED)}，缺一项就判不了签的是哪份字节",
        ))
        return False
    declared = input_value.get("artifact")
    if not isinstance(declared, Mapping):
        findings.append(_gate_finding(
            "E_FIELD_MISSING", "/input/artifact",
            "报告缺 input.artifact：注册门无法核对实际绑定",
        ))
        return False
    relative = _claimed_path(artifact)
    if not relative:
        findings.append(_gate_finding(
            "E_FIELD_MISSING", "/input/artifact/path",
            "拿不到被签对象的仓库相对路径：字节哈希无从复核",
        ))
    else:
        try:
            data = (root / relative).read_bytes()
        except OSError as exc:
            findings.append(_gate_finding(
                "E_FIELD_MISSING", "/input/artifact/path",
                f"读不到被签对象 {relative}（{exc}）：字节哈希不能由报告自证",
            ))
        else:
            digest = sha256_hex(data)
            if declared.get("sha256") != digest:
                findings.append(_gate_finding(
                    "E_REVIEW_RECORD_STALE", "/input/artifact/sha256",
                    f"报告绑定 sha256={declared.get('sha256')}，"
                    f"{relative} 当前是 {digest}：内容在评审后改过，结论作废",
                ))
            if declared.get("bytes_len") != len(data):
                findings.append(_gate_finding(
                    "E_REVIEW_RECORD_STALE", "/input/artifact/bytes_len",
                    f"报告绑定 bytes_len={declared.get('bytes_len')}，"
                    f"{relative} 当前是 {len(data)}",
                ))
            for key in ("sha256", "bytes_len"):
                if key in artifact and artifact.get(key) != declared.get(key):
                    findings.append(_gate_finding(
                        "E_REVIEW_RECORD_STALE", f"/input/artifact/{key}",
                        f"本次注册声明的 {key}={artifact.get(key)} 与报告的 "
                        f"{declared.get(key)} 不一致",
                    ))
    if input_value.get("rubric") != review_schema.RUBRIC:
        findings.append(_gate_finding(
            "E_FIELD_OUT_OF_RANGE", "/input/rubric",
            f"rubric 版本必须是 {review_schema.RUBRIC}，"
            f"实际 {input_value.get('rubric')!r}",
        ))
    _check_materials(root, input_value.get("materials"), findings)
    scope_view, scope_problems = _scope_view(artifact.get("scope"))
    empty_scope = scope_view is not None and not scope_problems and not any(scope_view.values())
    pins_cover_scope = pin_only is True and empty_scope
    pins = input_value.get("pins")
    findings_before_pins = len(findings)
    _check_pins(
        root, pins, findings,
        require_events=required_pins is not None or pins_cover_scope,
        pin_only=pins_cover_scope, artifact=artifact,
    )
    # 必需 pin 集合：显式给出时用调用方从本次机器块算出的集合（注册门的前置态），
    # 否则保持“从已注册制品自己声明”的旧口径。PRD 没有上游 pin；其余 kind 在旧口径
    # 下必须能读出已注册制品的必需集合。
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
                for xpin in _extra_drawing_pins(
                    root, blk, pins, findings,
                    aid=identifier, rev=revision, path_hint=relative,
                ):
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
        findings.append(_gate_finding(
            "E_FIELD_MISSING", "/artifact/scope",
            "注册门需要**独立于报告**的 scope（anchors/req_refs/ac_refs/tasks）："
            "不拿报告的 coverage 自证覆盖；空范围不算覆盖",
        ))
        return False
    _check_coverage(scope_view, _coverage_view(report.get("coverage")), findings)
    return False

def binding_report(
    root: str | Path, artifact: Any, *, owner: str = "supervisor", due: str = "2026-12-31",
) -> dict[str, Any]:
    """读制品绑定的降级面（``milestones`` 的计划摘要缺失时可见降级）。

    返回 :func:`codist.review_store.binding` 的原样结构；不是里程碑制品时返回空报告。
    降级不是拒绝：调用方把它放进 ``gates(...)["binding"]`` 与登记回执，**不**让
    历史事件挡住 M6 自己的收口（M6 的 confirm 事件会带 ``plan_digest``）。

    里程碑的**注册前置态**（本次要确认的 ``rev`` 还没有 ``milestones.confirmed``）：
    计划绑定按定义要读确认事件里的 ``plan_digest``/pin/计数，而这条事件在门之后才
    写——此时结构上无法核对，跳过绑定（不是“读不到就编”，也不是放宽已注册版本）。
    已注册版本仍按原样判绑定。
    """
    if not isinstance(artifact, Mapping):
        return {"degraded": [], "debt": []}
    if artifact.get("kind") != "milestones":
        return {"ok": True, "code": "", "message": "", "input": None,
                "degraded": [], "debt": []}
    revision = artifact.get("rev")
    if not isinstance(revision, int):
        return {"degraded": [], "debt": []}
    artifact_id = str(artifact.get("id") or "PLAN")
    if not _has_plan_confirmation(root, revision):
        # 本次注册的新版本还没有确认事件：计划绑定无从核对，跳过（fail-open 只对
        # “尚未注册”这个前置态；已注册版本的绑定检查不受影响）。
        return {"ok": True, "code": "", "message": "", "input": None,
                "degraded": [], "debt": []}
    return review_store.binding(root, "milestones", artifact_id, revision,
                                owner=owner, due=due)

def _has_plan_confirmation(root: str | Path, revision: int) -> bool:
    """账本里是否已有该 ``rev`` 的 ``milestones.confirmed``；读不了按有处理（fail-closed）。

    读不了时返回 ``True``，让 :func:`review_store.binding` 自己报读取失败——
    “判不了”不能变成“跳过绑定”。
    """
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
