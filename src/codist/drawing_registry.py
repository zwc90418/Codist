"""图纸校验产物：``drawings/REGISTRY.json`` 与 ``drawings/<id>.rev<n>.json``。

两个文件都是校验器独占写的**派生物**：真值仍是图纸 md 与账本事件。
写入用临时文件 + 原子替换，内容用 canonical 形式；同版本同哈希不产生新字节。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Sequence

from .canonical import canonical_bytes, sha256_hex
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
    merged = merged_registry(entries, entry)
    if merged == entries:
        return
    _write_atomic(Path(root) / REGISTRY_PATH, registry_bytes(merged))


def merged_registry(
    entries: Sequence[dict[str, Any]], entry: dict[str, Any]
) -> list[dict[str, Any]]:
    """把 ``entry`` 合进条目表：已登记同版本同哈希原样返回，同版本不同哈希报错。

    纯函数（不写盘），``amend`` 用它先算出“提交后”的 registry 再一次性原子替换，
    失败时磁盘上的 ``REGISTRY.json`` 一个字节都不动。
    """
    existing = find_entry(entries, entry["drawing_id"], entry["revision"])
    if existing is not None:
        if existing.get("drawing_hash") == entry.get("drawing_hash"):
            return list(entries)
        raise RuntimeError(
            f"{entry['drawing_id']} rev{entry['revision']} 已登记为 "
            f"{existing.get('drawing_hash')}，不能写成 {entry.get('drawing_hash')}"
        )
    return list(entries) + [entry]


def registry_bytes(entries: Sequence[dict[str, Any]]) -> bytes:
    return canonical_bytes({"schema": REGISTRY_SCHEMA, "entries": list(entries)}) + b"\n"


def prior_revision(
    root: str | Path,
    drawing_id: str,
    revision: int,
    *,
    events: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """按 ``(drawing_id, revision)`` 读上一版的**已注册**机器块（差集门的比较对象）。

    返回 ``{drawing_id, revision, drawing_hash, tasks, scope, milestone}``；
    每个字段都从**账本核过的内容**得到，不信任 registry 的附加字段：

    - ``tasks``：``codist/drawing-json@1`` 产物逐字保留（traces / expected / done_when），
      产物字节 ``sha256`` 必须等于该 ``(id, rev)`` 的 ``drawing.validated.payload.json_hash``，
      且 ``drawing_hash`` 与同一事件相同；没给 ``events`` 时才退回 registry 条目对账；
    - ``scope``：由上一版任务的 traces 反推——注册过的图两个方向都成立
      （scope 全覆盖 + traces 不越界），所以 ``scope == union(traces)`` 是它的已注册事实；
    - ``milestone``：只取同 ``(id, rev)`` 事件 payload 里的 ``milestone``（封装 hash 覆盖），
      旧事件没有就退回**哈希对得上的已注册正文**（当前 md / `drawings/archive/<id>.rev<n>.md`），
      两处都没有就返回 ``None``，由调用方 fail-closed。重放**不会**补写事件（真账本不因
      校验长胖）；旧 revision 的补记路径是用普通 ``check`` 升一版——新事件自带 milestone。

    产物缺失/字节被改/版本不符/事件对不上时返回 ``None``：宁可不比较，也不拿当前
    工作树的同名块或未经核验的索引冒充上一版。
    """
    if not isinstance(drawing_id, str) or not drawing_id:
        return None
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        return None
    path = Path(root) / "drawings" / f"{drawing_id}.rev{revision}.json"
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return None
    if (
        not isinstance(data, dict)
        or data.get("schema") not in (None, ARTIFACT_SCHEMA)
        or data.get("drawing_id") != drawing_id
        or data.get("revision") != revision
        or not isinstance(data.get("drawing_hash"), str)
    ):
        return None
    digest = sha256_hex(raw)
    if events is None:
        entry = find_entry(load_registry(root), drawing_id, revision)
        if entry is None or entry.get("drawing_hash") != data["drawing_hash"]:
            return None
        payloads: list[dict[str, Any]] = []
    else:
        payloads = [
            event.get("payload")
            for event in events
            if isinstance(event, dict)
            and event.get("type") == "drawing.validated"
            and isinstance(event.get("payload"), dict)
            and event["payload"].get("drawing_id") == drawing_id
            and event["payload"].get("revision") == revision
        ]
        if not any(
            payload.get("json_hash") == digest
            and payload.get("drawing_hash") == data["drawing_hash"]
            for payload in payloads
        ):
            return None
    tasks = data.get("tasks") if isinstance(data.get("tasks"), list) else []
    milestone = next(
        (
            payload["milestone"]
            for payload in payloads
            if isinstance(payload.get("milestone"), str) and payload["milestone"]
        ),
        None,
    )
    if milestone is None and payloads:
        # 旧事件没有 milestone：退回**已注册正文**（当前 md 或历史快照），只要它的
        # drawing_hash 等于同 (id, rev) 事件的 hash——仍是链上核过的内容，不是猜。
        milestone = _milestone_from_text(root, drawing_id, revision, payloads)
    return {
        "drawing_id": drawing_id,
        "revision": revision,
        "drawing_hash": data["drawing_hash"],
        "tasks": tasks,
        "scope": _scope_from_tasks(tasks),
        "milestone": milestone,
    }


def _milestone_from_text(
    root: str | Path,
    drawing_id: str,
    revision: int,
    payloads: Sequence[dict[str, Any]],
) -> str | None:
    """从当前 md / ``drawings/archive/<id>.rev<n>.md`` 取 milestone，且必须 hash 对账。"""
    from .drawing_parse import parse_document

    known = {
        payload.get("drawing_hash")
        for payload in payloads
        if isinstance(payload.get("drawing_hash"), str)
    }
    candidates = [
        Path(root) / "drawings" / f"{drawing_id}.md",
        Path(root) / "drawings" / "archive" / f"{drawing_id}.rev{revision}.md",
    ]
    for path in candidates:
        try:
            block, errors = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if block is None or errors:
            continue
        if block.get("drawing_id") != drawing_id or block.get("revision") != revision:
            continue
        try:
            if drawing_hash(block) not in known:
                continue
        except (TypeError, ValueError, KeyError):
            continue
        milestone = block.get("milestone")
        if isinstance(milestone, str) and milestone:
            return milestone
    return None


def _scope_from_tasks(tasks: Sequence[Any]) -> dict[str, list[str]]:
    """已注册 revision 的 scope 等于它所有任务 traces 的并集（覆盖门的两个方向）。"""
    reqs: set[str] = set()
    acs: set[str] = set()
    for task in tasks:
        if not isinstance(task, dict):
            continue
        traces = task.get("traces")
        if not isinstance(traces, dict):
            continue
        reqs.update(item for item in traces.get("req_refs") or [] if isinstance(item, str))
        acs.update(item for item in traces.get("ac_refs") or [] if isinstance(item, str))
    return {"req_refs": sorted(reqs), "ac_refs": sorted(acs)}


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
