"""PRD 注册产物：``prd/REGISTRY.json`` 与 ``prd/<id>.rev<n>.json``。

两个文件都是校验器独占写的**派生物**：真值仍是 PRD 的 md 与账本事件。
写入用临时文件 + 原子替换，内容用 canonical 形式，重复注册不产生新字节。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .canonical import canonical_bytes
from .codes import finding
from .prd_parse import parse_document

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
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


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
