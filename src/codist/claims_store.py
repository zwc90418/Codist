"""``claims.json`` 读写、条款切分与原子节豁免（REQ-76）。"""

from __future__ import annotations

import json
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
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                          encoding="utf-8", newline="\n")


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
