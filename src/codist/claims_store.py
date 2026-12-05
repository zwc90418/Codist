"""``claims.json`` 读写、条款切分与原子节豁免（REQ-76）。"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import anchor_claims

SCHEMA = "codist/source-claims@1"
SCHEMA_V2 = "codist/source-claims@2"
SCHEMAS = frozenset({SCHEMA, SCHEMA_V2})
Verdicts = {"prd", "merged", "out_of_scope", "undecided", "waived", "to_prd"}
StrictVerdicts = frozenset({"prd", "to_prd", "out_of_scope", "undecided"})


def load(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("schema"), str)
        or data["schema"] not in SCHEMAS
        or not isinstance(data.get("claims"), dict)
    ):
        raise ValueError("claims.json 结构不合法")
    return data


def save(path: str | Path, data: dict[str, Any]) -> None:
    """原子写：完整序列化到同目录临时文件，再整体替换。

    直接截断原文件会在进程中断/写失败时丢掉全部既有 verdict；T06/D-02 要求
    原子写，因此这里先写 ``<name>.tmp``，``os.replace`` 失败时清理临时文件，
    原文件保持原字节。
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    temp = target.with_name(target.name + ".tmp")
    try:
        temp.write_bytes(payload)
        os.replace(temp, target)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def skeleton(document: dict[str, Any]) -> dict[str, Any]:
    """一条新条款的判定骨架；既有条目永远不经过这里重写。"""
    return {
        "verdict": "undecided",
        "digest": document.get("digest"),
        "anchor": document.get("anchor"),
    }


def merge(
    existing: dict[str, Any] | None, documents: list[dict[str, Any]]
) -> tuple[dict[str, Any], list[str]]:
    """按条款 id 增量合并：只为新 id 生成骨架，既有条目原样保留。

    返回 ``(合并后的完整文档, 新增 id 列表)``；不写盘。既有顶层键（``project`` /
    ``stats`` 等）一并保留，未在新文档出现的旧条款也不删除。
    """
    if existing is None:
        data: dict[str, Any] = {"schema": SCHEMA, "claims": {}}
    else:
        if not isinstance(existing, dict) or not isinstance(existing.get("claims"), dict):
            raise ValueError("claims.json 结构不合法")
        data = json.loads(json.dumps(existing, ensure_ascii=False))
    claims = data["claims"]
    added: list[str] = []
    for document in documents:
        claim_id = document.get("id")
        if not isinstance(claim_id, str) or not claim_id:
            continue
        if claim_id in claims:
            continue
        claims[claim_id] = skeleton(document)
        added.append(claim_id)
    return data, sorted(added)


def rebuild(documents: list[dict[str, Any]]) -> dict[str, Any]:
    """``--reset`` 的重建结果：只含当前文档切出的条款，全部 undecided。"""
    return {
        "schema": SCHEMA,
        "claims": {
            item["id"]: skeleton(item)
            for item in documents
            if isinstance(item.get("id"), str)
        },
    }


def atomic_valid(entry: dict[str, Any]) -> bool:
    atomic = entry.get("atomic")
    return isinstance(atomic, dict) and bool(atomic.get("owner")) and bool(atomic.get("due_milestone"))


def verdict_of(entry: dict[str, Any]) -> str:
    verdict = entry.get("verdict")
    return verdict if verdict in Verdicts else "undecided"


def claim_ids(project: str, file_name: str, claim: dict[str, Any]) -> tuple[str, str]:
    """把 ``anchor_claims.split`` 的局部 id 变成全仓唯一 id。

    返回 ``(条款 id, 锚点 id)``：``<project>/<file>#04#c01`` / ``<project>/<file>#04``。
    与 ``sources_model.document_anchors`` 的锚点 id 同前缀，两边可以互相核对。
    """
    prefix = f"{project}/{Path(file_name).stem}"
    return f"{prefix}{claim['id']}", f"{prefix}{claim['anchor']}"


def document_claims(directory: str | Path) -> list[dict[str, Any]]:
    """把一个项目的所有 ``*.md`` 切成条款（稳定 id + 正文摘要 + 行号）。"""
    base = Path(directory)
    claims: list[dict[str, Any]] = []
    for path in sorted(base.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        for claim in anchor_claims.split(text):
            claim_id, anchor_id = claim_ids(base.name, path.name, claim)
            claims.append({**claim, "id": claim_id, "anchor": anchor_id, "file": path.name})
    return claims
