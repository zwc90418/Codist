"""图纸校验产物：``drawings/REGISTRY.json`` 与 ``drawings/<id>.rev<n>.json``。

两个文件都是校验器独占写的**派生物**：真值仍是图纸 md 与账本事件。
写入用临时文件 + 原子替换，内容用 canonical 形式；同版本同哈希不产生新字节。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Sequence

from .canonical import canonical_bytes
from .drawing_schema import drawing_hash

REGISTRY_SCHEMA = "codist/drawing-registry@1"
ARTIFACT_SCHEMA = "codist/drawing-json@1"
REGISTRY_PATH = Path("drawings") / "REGISTRY.json"


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


def _write_if_changed(path: Path, data: bytes) -> bool:
    if path.exists() and path.read_bytes() == data:
        return False
    _write_atomic(path, data)
    return True


def load_registry(root: str | Path = ".") -> list[dict[str, Any]]:
    """读 ``drawings/REGISTRY.json``；不存在视为空。"""
    path = Path(root) / REGISTRY_PATH
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"drawings registry 不是合法 JSON：{path}") from exc
    if not isinstance(data, dict) or data.get("schema") != REGISTRY_SCHEMA:
        raise RuntimeError(f"drawings registry schema 必须是 {REGISTRY_SCHEMA}：{path}")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise RuntimeError(f"drawings registry entries 必须是数组：{path}")
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("drawing_id"), str):
            raise RuntimeError(f"drawings registry 条目缺 drawing_id：{path}")
        if not isinstance(entry.get("revision"), int) or not isinstance(
            entry.get("drawing_hash"), str
        ):
            raise RuntimeError(f"drawings registry 条目缺 revision / drawing_hash：{path}")
    return entries


def find_entry(
    entries: Sequence[dict[str, Any]], drawing_id: str, revision: int
) -> dict[str, Any] | None:
    for entry in entries:
        if entry.get("drawing_id") == drawing_id and entry.get("revision") == revision:
            return entry
    return None


def append_registry(root: str | Path, entry: dict[str, Any]) -> None:
    """追加一条登记；同版本同哈希视为已登记，同版本不同哈希报内部错误。"""
    entries = load_registry(root)
    existing = find_entry(entries, entry["drawing_id"], entry["revision"])
    if existing is not None:
        if existing.get("drawing_hash") == entry.get("drawing_hash"):
            return
        raise RuntimeError(
            f"{entry['drawing_id']} rev{entry['revision']} 已登记为 "
            f"{existing.get('drawing_hash')}，不能写成 {entry.get('drawing_hash')}"
        )
    entries.append(entry)
    data = canonical_bytes({"schema": REGISTRY_SCHEMA, "entries": entries}) + b"\n"
    _write_atomic(Path(root) / REGISTRY_PATH, data)


def artifact_path(root: str | Path, block: dict[str, Any]) -> Path:
    return Path(root) / "drawings" / f"{block['drawing_id']}.rev{block['revision']}.json"


def _sorted_by_id(value: Any, key: str) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return sorted(
        (item for item in value if isinstance(item, dict)),
        key=lambda item: str(item.get(key, "")),
    )


def _sorted_edges(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return sorted(
        (item for item in value if isinstance(item, dict)),
        key=lambda item: (str(item.get("from", "")), str(item.get("to", ""))),
    )


def artifact_document(block: dict[str, Any]) -> dict[str, Any]:
    """生成 ``codist/drawing-json@1``：键序固定、tasks / wiring 按 id 排序。"""
    architecture = block["architecture"]
    output: dict[str, Any] = {
        "layers": _sorted_by_id(architecture.get("layers"), "id"),
        "modules": _sorted_by_id(architecture.get("modules"), "id"),
        "forbidden_edges": _sorted_edges(architecture.get("forbidden_edges")),
        "ceilings": architecture.get("ceilings", {}),
        "entrypoints": _sorted_by_id(architecture.get("entrypoints"), "id"),
        "wiring": _sorted_by_id(architecture.get("wiring"), "id"),
    }
    if "arch" in architecture:
        # @6 的 ARCH pin 是架构声明的一部分，产物必须原样保留；@5 及更早没有该键，
        # 所以既有产物的字节不变（R12：只加可选键，不改旧语义）。
        output["arch"] = architecture["arch"]
    if "resident" in architecture:
        output["resident"] = architecture["resident"]
    if "adr" in architecture:
        output["adr"] = _sorted_by_id(architecture.get("adr"), "id")
    forbidden = block.get("forbidden")
    return {
        "schema": ARTIFACT_SCHEMA,
        "drawing_id": block["drawing_id"],
        "revision": block["revision"],
        "drawing_hash": drawing_hash(block),
        "prd": block["prd"],
        "architecture": output,
        "tasks": _sorted_by_id(block.get("tasks"), "task_id"),
        "forbidden": sorted(item for item in forbidden if isinstance(item, str))
        if isinstance(forbidden, list)
        else [],
        "validator": {"name": "codist.drawing", "version": 1},
        "verdict": "pass",
    }


def artifact_bytes(block: dict[str, Any]) -> bytes:
    return canonical_bytes(artifact_document(block)) + b"\n"


def write_artifact(root: str | Path, block: dict[str, Any]) -> Path:
    """写图纸 json；同内容不重写，保证重复校验字节一致。"""
    path = artifact_path(root, block)
    _write_if_changed(path, artifact_bytes(block))
    return path
