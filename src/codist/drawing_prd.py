"""图纸对 PRD 的四方核对：正文、registry、账本事件、注册产物。

``prd.hash`` 是图纸追溯的锚点；只比对 registry 不够——registry 是派生物，
账本事件才是真值。这里把四者放在一起，任何一侧不一致都报
``E_PRD_HASH_MISMATCH``，并给出一句能直接改的说明。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .canonical import prd_hash
from .drawing_codes import drawing_finding
from .drawing_schema import add, is_dict
from .prd import read_document as read_prd_document
from .prd_registry import find_entry as find_prd_entry


def check_prd_consistency(
    block: dict[str, Any],
    prd_block: Any,
    events: Iterable[dict[str, Any]] | None,
    artifact_dir: str | Path | None,
    prd_entries: Iterable[dict[str, Any]] | None,
    findings: list[dict[str, str]],
) -> None:
    """PRD 正文 / registry / 账本 / 产物四方交叉核对。"""
    prd = block["prd"]
    prd_id = prd.get("id")
    revision = prd.get("rev")
    wanted = prd.get("hash")
    if is_dict(prd_block):
        _check_prd_document(prd_block, prd_id, revision, wanted, findings)
    if prd_entries is not None:
        _check_prd_registry(list(prd_entries), prd_id, revision, wanted, findings)
    if events is not None:
        _check_prd_event(list(events), prd_id, revision, wanted, findings)
    if artifact_dir is not None:
        _check_prd_artifact(Path(artifact_dir), prd_id, revision, wanted, findings)


def _check_prd_document(
    prd_block: dict[str, Any],
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    if prd_block.get("prd_id") != prd_id or prd_block.get("revision") != revision:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"图纸引用 {prd_id} rev{revision}，但正文是 "
            f"{prd_block.get('prd_id')} rev{prd_block.get('revision')}",
        )
        return
    actual = prd_hash(prd_block)
    if actual != wanted:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"prd.hash 与 prd/{prd_id}.md 重算值不符；重算值是 {actual}",
        )


def _check_prd_registry(
    entries: list[dict[str, Any]],
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    entry = find_prd_entry(entries, prd_id, revision)
    if entry is None:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"prd/REGISTRY.json 没有 {prd_id} rev{revision} 的登记",
        )
    elif entry.get("prd_hash") != wanted:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"prd/REGISTRY.json 里是 {entry.get('prd_hash')}，与 prd.hash 不符",
        )


def _check_prd_event(
    events: list[dict[str, Any]],
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    body: dict[str, Any] | None = None
    for event in events:
        if not is_dict(event) or event.get("type") != "prd.registered":
            continue
        payload = event.get("payload")
        if (
            is_dict(payload)
            and payload.get("prd_id") == prd_id
            and payload.get("revision") == revision
        ):
            body = payload
            break
    if body is None:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"账本没有 {prd_id} rev{revision} 的 prd.registered 事件",
        )
    elif body.get("prd_hash") != wanted:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"账本事件里的 prd_hash 是 {body.get('prd_hash')}，与 prd.hash 不符",
        )


def _check_prd_artifact(
    directory: Path,
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    path = directory / f"{prd_id}.rev{revision}.json"
    try:
        artifact = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"读不到 PRD 产物 {path.name}；先跑 prd register 生成",
        )
        return
    if not is_dict(artifact) or artifact.get("prd_hash") != wanted:
        stored = artifact.get("prd_hash") if is_dict(artifact) else None
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"PRD 产物 {path.name} 里的 prd_hash 是 {stored}，与 prd.hash 不符",
        )


def read_prd_block(
    root: str | Path, block: dict[str, Any]
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """读图纸钉住的那一版 PRD。

    图纸钉的是"我校验时依据的那一版"，那是历史事实：正文升版之后，旧图仍应
    对着当初那一版校验。所以先看正文是不是同一版，不是就读该版本的注册产物。
    """
    prd_id = block["prd"].get("id")
    revision = block["prd"].get("rev")
    path = Path(root) / "prd" / f"{prd_id}.md"
    if not path.exists():
        return None, [
            drawing_finding(
                "E_TRACE_UNKNOWN",
                "/prd",
                f"读不到 prd/{prd_id}.md，无法核对 req/ac id",
            )
        ]
    prd_block, findings = read_prd_document(path)
    if prd_block is None:
        codes = "、".join(sorted({item["code"] for item in findings})) or "解析失败"
        return None, [
            drawing_finding(
                "E_TRACE_UNKNOWN",
                "/prd",
                f"prd/{prd_id}.md 无法解析（{codes}），无法核对 req/ac id",
            )
        ]
    if prd_block.get("revision") == revision:
        return prd_block, []
    pinned = Path(root) / "prd" / f"{prd_id}.rev{revision}.json"
    if pinned.exists():
        try:
            data = json.loads(pinned.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            data = None
        machine = data.get("machine") if isinstance(data, dict) else None
        if is_dict(machine):
            return machine, []
    return None, [
        drawing_finding(
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"{prd_id} rev{revision} 既不是当前正文版本，也没有注册产物；先注册该版本",
        )
    ]
