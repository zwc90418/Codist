"""ARCH 真值与提交顺序：快照 → 事件 → 索引；重建不删有引用快照（REQ-86）。"""

from __future__ import annotations

from typing import Any, Callable, Iterable


def commit(snapshot: Callable[[], Any], append_event: Callable[[], Any],
           write_index: Callable[[Any], None]) -> dict[str, Any]:
    """固定顺序：内容快照（按 hash 幂等）→ 事件（提交点）→ 索引（可重建）。

    事件写失败时快照成为可回收孤儿，索引不写；事件写成功后索引失败，
    只能由重建修复，不能删快照。
    """
    stored = snapshot()
    event = append_event()
    write_index(event)
    return {"snapshot": stored, "event": event}


def rebuild(events: Iterable[dict[str, Any]], snapshots: dict[str, Any]) -> dict[str, Any]:
    """只重建索引；保留所有被事件引用的快照，孤儿不自动删除。"""
    referenced: set[str] = set()
    index: dict[str, dict[str, Any]] = {}
    for event in events:
        payload = event.get("payload") if isinstance(event, dict) else None
        if not isinstance(payload, dict):
            continue
        key = payload.get("arch_hash") or payload.get("drawing_hash") or payload.get("prd_hash")
        if isinstance(key, str):
            referenced.add(key)
            index[key] = event
    kept = {key: value for key, value in snapshots.items() if key in referenced}
    return {"index": index, "kept": kept, "orphans": sorted(set(snapshots) - referenced)}
