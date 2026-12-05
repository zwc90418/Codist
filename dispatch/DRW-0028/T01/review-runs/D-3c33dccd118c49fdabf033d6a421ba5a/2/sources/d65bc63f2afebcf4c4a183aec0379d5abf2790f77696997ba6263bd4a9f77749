"""装载里程碑前置关系与经账本核验的图纸引用视图。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .canonical import sha256_hex
from .drawing_parse import parse_document
from .drawing_registry import load_registry
from .drawing_schema import drawing_hash, is_dict, is_str, items


#: 一次校验最多加载多少个被引用 view（防止引用链失控）。
MAX_REFERENCED_VIEWS = 32


def working_drawing_paths(root: str | Path = ".") -> list[Path]:
    directory = Path(root) / "drawings"
    return sorted(directory.glob("DRW-*.md")) if directory.is_dir() else []


def read_repo_drawing(
    root: str | Path, drawing_id: str, *, strict_io: bool = False
) -> dict[str, Any] | None:
    path = Path(root) / "drawings" / f"{drawing_id}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeError):
        return None
    except OSError as exc:
        if not strict_io:
            return None
        if not exc.filename:
            exc.filename = str(path)
        raise
    try:
        block, findings = parse_document(text)
    except (TypeError, ValueError, RecursionError):
        return None
    return block if block is not None and not findings else None


def dry_run_input(root: str | Path, drawing_id: str) -> tuple[Path, str | None]:
    path = Path(root) / "dispatch" / drawing_id / "dry-run.md"
    try:
        return path, path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return path, None


def load_referenced_drawings(
    block: dict[str, Any],
    root: str | Path = ".",
    events: Iterable[dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """``@4`` 引用形式指向的被引用图纸数据（含链式引用的中间图）。

    key 是 ``"DRW-0002@21"``（按 ``(drawing_id, revision)`` 去重）。先从本块
    ``entrypoints[]`` 的 ``ref`` 直接目标入队，再扫描每个已加载 view 的
    ``entrypoints[]``，把它们的 ``ref`` 继续入队；最多加载
    ``MAX_REFERENCED_VIEWS`` 个 view。

    **真实性核验**（``events`` 是账本已校验事件，``None`` 表示没有可核验事件，
    一律不返回——不拿未注册内容当证据）：

    - 产物 ``drawings/<id>.rev<rev>.json``：原始字节的 ``sha256`` 必须等于该
      ``(id, rev)`` 的 ``drawing.validated`` 事件 ``payload.json_hash``，且
      ``payload.drawing_hash`` 与产物里的 ``drawing_hash`` 相同；
    - 无产物时回退 ``drawings/<id>.md``：要求该块 ``revision == ref.revision`` 且
      ``drawing_hash`` 与该 ``(id, rev)`` 事件的 ``payload.drawing_hash`` 相同；
    - ``handover`` 只取**自身已注册**的 md 机器块（同 ``(drawing_id, revision)``
      事件且 hash 相同），否则当 ``[]``：未注册草稿不能当依赖边证据。

    任何 ``OSError`` / ``UnicodeError`` / JSON 错误都返回缺省（该 view 不进 map，
    由 ``E_ENTRY_REF_UNKNOWN_*`` 报），检查不因此崩溃。
    """
    index = _validated_index(events)
    pending: list[tuple[str, int]] = []
    architecture = block.get("architecture") if is_dict(block.get("architecture")) else {}
    raw = architecture.get("entrypoints")
    for entrypoint in raw if isinstance(raw, list) else []:
        target = _ref_target_of(entrypoint)
        if target is not None:
            pending.append(target[:2])
    result: dict[str, dict[str, Any]] = {}
    seen: set[tuple[str, int]] = set()
    while pending and len(seen) < MAX_REFERENCED_VIEWS:
        drawing_id, revision = pending.pop(0)
        if (drawing_id, revision) in seen:
            continue
        seen.add((drawing_id, revision))
        data = _read_referenced_drawing(Path(root), drawing_id, revision, index)
        if data is None:
            continue
        result[f"{drawing_id}@{revision}"] = data
        for entrypoint in data.get("entrypoints") or []:
            target = _ref_target_of(entrypoint)
            if target is not None and target[:2] not in seen:
                pending.append(target[:2])
    return result


def load_milestone_after(root: str | Path = ".") -> dict[str, tuple[str, ...]] | None:
    """读取已确认划分的直接 ``after`` 关系。文件不可读或结构无效时返回 ``None``。"""
    path = Path(root) / "docs" / "plan.milestones.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError, RecursionError):
        return None
    raw = data.get("milestones") if is_dict(data) else None
    if not isinstance(raw, list) or not raw:
        return None
    after: dict[str, tuple[str, ...]] = {}
    for item in raw:
        if not is_dict(item) or not is_str(item.get("id")):
            return None
        milestone = item["id"]
        if not milestone.strip() or milestone in after:
            return None
        dependencies = item.get("after")
        if not isinstance(dependencies, list):
            return None
        if any(not is_str(dep) or not dep.strip() for dep in dependencies):
            return None
        after[milestone] = tuple(dependencies)
    return after


def load_registered_entrypoints(
    root: str | Path = ".",
    events: Iterable[dict[str, Any]] | None = None,
    *,
    exclude_drawing_id: str | None = None,
) -> list[dict[str, Any]]:
    """已注册图纸**当前已登记版本**的创建形式入口（``E_ENTRY_RELABELED`` 的对照表）。

    每张图取 ``drawings/REGISTRY.json`` 里最大的 revision，只收**已注册且可信**的机器块
    （``_read_referenced_drawing``：产物字节对账本 ``json_hash``、或 md 机器块自身 hash
    与账本事件一致）。读不到 / 核不过的图**不进表**——不拿未注册内容当“既有入口”证据。
    引用形式的入口（``ref``）自己不创建命令，也不进表（创建者读原图）。
    ``exclude_drawing_id`` 排除本图自己（本图的入口不能当自己的孪生）。
    """
    latest: dict[str, int] = {}
    for entry in load_registry(root):
        if not is_dict(entry):
            continue
        drawing_id, revision = entry.get("drawing_id"), entry.get("revision")
        if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
            continue
        if drawing_id == exclude_drawing_id:
            continue
        if revision > latest.get(drawing_id, -1):
            latest[drawing_id] = revision
    index = _validated_index(events)
    result: list[dict[str, Any]] = []
    for drawing_id in sorted(latest):
        revision = latest[drawing_id]
        data = _read_referenced_drawing(Path(root), drawing_id, revision, index)
        if data is None:
            continue
        for entrypoint in data.get("entrypoints") or []:
            if not is_dict(entrypoint) or is_dict(entrypoint.get("ref")):
                continue
            if not is_str(entrypoint.get("invoke")):
                continue
            result.append(
                {
                    "drawing_id": drawing_id,
                    "revision": revision,
                    "entrypoint": entrypoint.get("id"),
                    "invoke": entrypoint.get("invoke"),
                    "created_by": entrypoint.get("created_by"),
                }
            )
    return result


def _ref_target_of(entry: Any) -> tuple[str, int, str] | None:
    """入口引用形式的三元组；不是引用形式或形状不全返回 ``None``。"""
    if not is_dict(entry):
        return None
    ref = entry.get("ref")
    if not is_dict(ref):
        return None
    drawing_id, revision, entrypoint = (
        ref.get("drawing_id"), ref.get("revision"), ref.get("entrypoint"),
    )
    if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
        return None
    return drawing_id, revision, entrypoint if is_str(entrypoint) else ""


def _validated_index(
    events: Iterable[dict[str, Any]] | None,
) -> dict[tuple[str, int], list[dict[str, Any]]]:
    """``(drawing_id, revision)`` → 它的 ``drawing.validated`` payload 列表。"""
    index: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for event in events or ():
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        drawing_id, revision = payload.get("drawing_id"), payload.get("revision")
        if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
            continue
        index.setdefault((drawing_id, revision), []).append(payload)
    return index


def _read_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def _read_bytes_strict(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:
        if not exc.filename:
            exc.filename = str(path)
        raise


def _read_markdown_block(path: Path, *, strict_io: bool = False) -> dict[str, Any] | None:
    raw = _read_bytes_strict(path) if strict_io else _read_bytes(path)
    if raw is None:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeError:
        return None
    try:
        parsed, findings = parse_document(text)
    except (ValueError, TypeError, RecursionError):
        return None
    return parsed if parsed is not None and not findings else None


#: 历史 revision 的正文快照目录。主 md 升版后，被引用旧 revision 的原图 schema 与
#: 声明序 wiring 只能从这个快照拿；快照同样要过 ``drawing_hash`` 与账本事件核对。
HISTORICAL_DRAWINGS = "drawings/archive"


def _read_historical_block(
    root: Path, drawing_id: str, revision: int
) -> dict[str, Any] | None:
    """``drawings/archive/<id>.rev<rev>.md`` 的机器块；不是该 revision 时返回 ``None``。

    只认**恰好**该 revision 的快照：主 md 已升版时用它补回原图契约版本与声明序
    wiring；快照不存在就不猜（``E_ENTRY_REF_RESOLUTION`` 照旧拒绝不可证的引用），
    快照存在但存在权限/IO 故障时原样上抛 ``OSError``。
    """
    block = _read_markdown_block(
        root / HISTORICAL_DRAWINGS / f"{drawing_id}.rev{revision}.md",
        strict_io=True,
    )
    if block is None or block.get("revision") != revision:
        return None
    return block


def _parse_json(raw: bytes | None) -> Any:
    if raw is None:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        return None


def _artifact_authentic(
    artifact: Any, raw: bytes | None, payloads: list[dict[str, Any]]
) -> bool:
    """产物字节与账本事件对得上：``json_hash`` 与 ``drawing_hash`` 都必须一致。"""
    if raw is None or not is_dict(artifact) or not is_str(artifact.get("drawing_hash")):
        return False
    digest = sha256_hex(raw)
    return any(
        payload.get("json_hash") == digest
        and payload.get("drawing_hash") == artifact["drawing_hash"]
        for payload in payloads
    )


def _block_authentic(
    markdown: dict[str, Any], payloads: list[dict[str, Any]]
) -> bool:
    """md 机器块本身已注册：同 ``(id, rev)`` 事件的 ``drawing_hash`` 与重算值相同。"""
    digest = drawing_hash(markdown)
    return any(payload.get("drawing_hash") == digest for payload in payloads)


def _read_referenced_drawing(
    root: Path,
    drawing_id: str,
    revision: int,
    index: dict[tuple[str, int], list[dict[str, Any]]],
) -> dict[str, Any] | None:
    """一张被引用图的可信内容；产物/正文都核不过时返回 ``None``。

    正文优先取 ``drawings/<id>.md``；主 md 已经升到别的 revision 时，退回
    ``drawings/archive/<id>.rev<rev>.md`` 的历史正文快照。两条来源都必须通过
    :func:`_block_authentic`（``drawing_hash`` 等于该 ``(id, rev)`` 事件），
    所以正文是同一份已注册内容的可核验副本。``handover`` 随被引用的 revision
    固定。该版本正文缺失或核验失败时，``handover`` 为 ``[]``。
    """
    markdown = _read_markdown_block(root / "drawings" / f"{drawing_id}.md")
    contract = markdown
    if contract is None or contract.get("revision") != revision:
        try:
            contract = _read_historical_block(root, drawing_id, revision)
        except OSError:
            contract = None
    raw = _read_bytes(root / "drawings" / f"{drawing_id}.rev{revision}.json")
    artifact = _parse_json(raw)
    payloads = index.get((drawing_id, revision), [])
    artifact_ok = (
        is_dict(artifact)
        and artifact.get("drawing_id") == drawing_id
        and artifact.get("revision") == revision
        and _artifact_authentic(artifact, raw, payloads)
    )
    contract_ok = (
        contract is not None
        and contract.get("drawing_id") == drawing_id
        and contract.get("revision") == revision
        and _block_authentic(contract, payloads)
    )
    if artifact_ok:
        source, digest = artifact, artifact["drawing_hash"]
    elif contract is not None and contract_ok:
        source, digest = contract, drawing_hash(contract)
    else:
        return None
    architecture = source.get("architecture")
    entrypoints = items((architecture if is_dict(architecture) else {}).get("entrypoints"))
    content = {
        "drawing_id": drawing_id,
        "revision": revision,
        "drawing_hash": digest,
        "tasks": items(source.get("tasks")),
        "entrypoints": entrypoints,
    }
    # 产物是 ``codist/drawing-json@1``，不含原图契约版本，wiring 还按 id 排过序；
    # 只有同 (id, rev) 的 md 机器块也通过注册核验（字节未改写）时，才把
    # “原图 schema + 声明序 wiring”带进可信 view，供 @5 引用链整链复核。
    # md 不可信就**不猜**：宁可不做整链复核（`E_ENTRY_REF_*` 仍照常判）。
    if contract is not None and contract_ok:
        architecture = contract.get("architecture")
        content["schema"] = contract.get("schema")
        content["milestone"] = contract.get("milestone")
        content["architecture"] = {
            "wiring": items((architecture if is_dict(architecture) else {}).get("wiring")),
            "entrypoints": entrypoints if artifact_ok else list(entrypoints),
        }
    content["handover"] = _trusted_handover(contract if contract_ok else None, index, drawing_id)
    return content


def _trusted_handover(
    markdown: dict[str, Any] | None,
    index: dict[tuple[str, int], list[dict[str, Any]]],
    expected_drawing_id: str,
) -> list[dict[str, Any]]:
    """只取被引用 revision 的已注册 md 机器块里的 ``handover``。

    调用方按引用 revision 选取主 md 或归档。这里再核对图纸身份与该块的
    ``(id, rev)`` 注册事件及 hash。正文缺失或核验失败时返回 ``[]``。
    """
    if markdown is None or markdown.get("drawing_id") != expected_drawing_id:
        return []
    drawing_id, revision = markdown.get("drawing_id"), markdown.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
        return []
    if not _block_authentic(markdown, index.get((drawing_id, revision), [])):
        return []
    return items(markdown.get("handover"))
