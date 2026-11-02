"""``claims.json`` 读写与原子节豁免（REQ-76）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SCHEMA = "codist/source-claims@1"
Verdicts = {"prd", "merged", "out_of_scope", "undecided", "waived"}


def load(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA or not isinstance(data.get("claims"), dict):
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
