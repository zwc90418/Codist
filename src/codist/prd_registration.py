"""PRD 注册一致性：registry、账本事件、注册产物三方交叉核对。

``check`` 会传真实的 ``ledger_events`` 与 ``artifact_dir``；``register`` 修复
路径只做纯内容校验（两者为 None），因为它要用同一份内容重建索引与产物。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .canonical import prd_hash
from .prd_schema import add, is_int


def check_registry(
    block: dict[str, Any],
    entries: Iterable[dict[str, Any]],
    findings: list[dict[str, str]],
    *,
    ledger_events: Iterable[dict[str, Any]] | None = None,
    artifact_dir: str | Path | None = None,
) -> None:
    """版本唯一性与一致性：同版本不许改写，首版必须是 1。"""
    prd_id = block.get("prd_id")
    revision = block.get("revision")
    if not isinstance(prd_id, str) or not is_int(revision):
        return
    mine = [
        entry
        for entry in entries
        if isinstance(entry, dict) and entry.get("prd_id") == prd_id
    ]
    versions = [entry["revision"] for entry in mine if is_int(entry.get("revision"))]
    ledger = _ledger_index(ledger_events, prd_id)

    if not versions:
        _check_first(prd_id, revision, ledger, findings)
        return

    stored = next(
        (entry for entry in mine if entry.get("revision") == revision), None
    )
    if stored is not None:
        if stored.get("prd_hash") != prd_hash(block):
            add(
                findings,
                "E_REVISION_REWRITTEN",
                "/revision",
                f"{prd_id} rev{revision} 已登记，但机器块内容哈希不同；同版本不许改写",
            )
            return
        _check_registered_pair(prd_id, revision, stored, ledger, artifact_dir, findings)
        return

    _check_next_revision(prd_id, revision, versions, ledger, findings)


def _check_first(
    prd_id: str,
    revision: int,
    ledger: dict[int, dict[str, Any]] | None,
    findings: list[dict[str, str]],
) -> None:
    if ledger is not None and revision in ledger:
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "账本已注册该版本，但 registry 缺条目；跑 prd register 重建索引",
        )
    elif revision != 1:
        add(
            findings,
            "E_REVISION_NOT_MONOTONIC",
            "/revision",
            "首次注册必须是 revision 1",
        )


def _check_next_revision(
    prd_id: str,
    revision: int,
    versions: list[int],
    ledger: dict[int, dict[str, Any]] | None,
    findings: list[dict[str, str]],
) -> None:
    if ledger is not None and revision in ledger:
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "账本已注册该版本，但 registry 缺条目；跑 prd register 重建索引",
        )
        return
    known = versions + (list(ledger) if ledger else [])
    max_revision = max(known)
    if revision != max_revision + 1:
        add(
            findings,
            "E_REVISION_NOT_MONOTONIC",
            "/revision",
            f"revision 必须是 {max_revision + 1}（已知最大版本 {max_revision}）",
        )


def _ledger_index(
    events: Iterable[dict[str, Any]] | None, prd_id: str
) -> dict[int, dict[str, Any]] | None:
    if events is None:
        return None
    index: dict[int, dict[str, Any]] = {}
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "prd.registered":
            continue
        body = event.get("payload")
        if not isinstance(body, dict) or body.get("prd_id") != prd_id:
            continue
        revision = body.get("revision")
        if is_int(revision):
            index[revision] = body
    return index


def _check_registered_pair(
    prd_id: str,
    revision: int,
    entry: dict[str, Any],
    ledger: dict[int, dict[str, Any]] | None,
    artifact_dir: str | Path | None,
    findings: list[dict[str, str]],
) -> None:
    if ledger is not None:
        _check_ledger_pair(revision, entry, ledger, findings)
    if artifact_dir is not None:
        _check_artifact(prd_id, revision, entry, Path(artifact_dir), findings)


def _check_ledger_pair(
    revision: int,
    entry: dict[str, Any],
    ledger: dict[int, dict[str, Any]],
    findings: list[dict[str, str]],
) -> None:
    body = ledger.get(revision)
    if body is None:
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "registry 已登记，但账本没有对应的 prd.registered 事件",
        )
    elif (
        body.get("prd_hash") != entry.get("prd_hash")
        or body.get("digest") != entry.get("digest")
    ):
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "registry 与账本事件的 prd_hash / digest 不一致",
        )


def _check_artifact(
    prd_id: str,
    revision: int,
    entry: dict[str, Any],
    artifact_dir: Path,
    findings: list[dict[str, str]],
) -> None:
    path = artifact_dir / f"{prd_id}.rev{revision}.json"
    if not path.exists():
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            f"注册产物 {path.name} 缺失；跑 prd register 重建",
        )
        return
    try:
        artifact = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            f"注册产物 {path.name} 不是合法 JSON",
        )
        return
    if (
        artifact.get("prd_hash") != entry.get("prd_hash")
        or artifact.get("digest") != entry.get("digest")
    ):
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            f"注册产物 {path.name} 与 registry 的 prd_hash / digest 不一致",
        )
