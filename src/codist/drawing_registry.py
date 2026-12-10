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

#: ``drawing registry rebuild`` 的三个终态码。它们只属于重建入口，不进
#: ``drawing_codes.DRAWING_CODES`` 的校验器闭集（那套码由 ``drawing_finding`` 发）。
REBUILD_FIXES: dict[str, str] = {
    "E_REGISTRY_ARTIFACT": (
        "账本事件指向的产物缺失或被改过：恢复 drawings/<id>.rev<n>.json 的原字节，"
        "或按该事件重新生成产物后再重建索引"
    ),
    "E_REGISTRY_ORPHAN": (
        "registry 里有账本没有的孤儿条目：先查它是不是一次崩溃留下的半成品；"
        "确认无对应事件后用 operator 授权的动作删掉，rebuild 不会静默删除"
    ),
    "E_REGISTRY_DRIFT": (
        "registry 条目与账本事件的值不一致：以账本为准；先确认差异原因，"
        "rebuild 不会静默覆盖已有值"
    ),
}


def _rebuild_finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)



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


def write_registry(root: str | Path, entries: Sequence[dict[str, Any]]) -> bool:
    """把 ``entries`` 写成 canonical registry；同字节不重写。返回是否真的写盘。"""
    path = Path(root) / REGISTRY_PATH
    data = registry_bytes(entries)
    if path.exists() and path.read_bytes() == data:
        return False
    _write_atomic(path, data)
    return True


def byte_drift_finding() -> dict[str, str]:
    """``--check`` 的字节/顺序漂移：没有逐条差异能解释时也要有共同的 finding。"""
    return _rebuild_finding(
        "E_REGISTRY_DRIFT", REGISTRY_PATH.as_posix(),
        "条目顺序或字节与账本派生结果不一致",
    )


def _artifact_matches(
    root: str | Path, payload: dict[str, Any]
) -> tuple[dict[str, Any] | None, str | None]:
    """核对 ``drawings/<id>.rev<n>.json`` 与事件 payload；返回 ``(产物, 错误说明)``。

    真值是「账本事件 + 产物字节」：字节 sha256 必须等于 ``payload.json_hash``，
    产物里的 ``drawing_hash`` / ``prd.hash`` 必须与事件一致。任一项对不上就是
    产物问题，调用方记 ``E_REGISTRY_ARTIFACT``，不拿半截产物重建索引。
    """
    path = (
        Path(root) / "drawings"
        / f"{payload['drawing_id']}.rev{payload['revision']}.json"
    )
    label = f"drawings/{payload['drawing_id']}.rev{payload['revision']}.json"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"{label} 读不到：{exc}"
    if sha256_hex(raw) != payload["json_hash"]:
        return None, f"{label} 的字节 sha256 与事件 payload.json_hash 不一致"
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return None, f"{label} 不是合法 UTF-8 JSON"
    if not isinstance(data, dict):
        return None, f"{label} 不是 JSON 对象"
    if data.get("schema") not in (None, ARTIFACT_SCHEMA):
        return None, f"{label} 的 schema 必须是 {ARTIFACT_SCHEMA}"
    if (
        data.get("drawing_id") != payload["drawing_id"]
        or data.get("revision") != payload["revision"]
    ):
        return None, f"{label} 的 (drawing_id, revision) 与事件不一致"
    if data.get("drawing_hash") != payload["drawing_hash"]:
        return None, f"{label} 的 drawing_hash 与事件不一致"
    prd = data.get("prd")
    if not isinstance(prd, dict) or prd.get("hash") != payload["prd"]["hash"]:
        return None, f"{label} 的 prd.hash 与事件不一致"
    return data, None


def rebuild_entries(
    root: str | Path, events: Sequence[dict[str, Any]], *, allow_corrupt_existing: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """从**已校验**的 ``drawing.validated`` 事件重建 registry 条目（纯读，不写盘）。

    - 事件按 ``seq`` 排序；只认 ``drawing.validated``，其余类型忽略；
    - 同 ``(drawing_id, revision)`` 重复只取第一条；后续事件哈希不一致 →
      ``E_REGISTRY_DRIFT``（账本自身矛盾，不猜哪条对）；
    - 每条事件必须有可核对的 ``drawings/<id>.rev<n>.json``：字节 ``sha256`` 等于
      ``payload.json_hash``，产物 ``drawing_hash`` / ``prd.hash`` 与 payload 一致；
      缺失或被改 → ``E_REGISTRY_ARTIFACT``，该条不进条目表；
    - 现有 registry 有、账本没有 → ``E_REGISTRY_ORPHAN``（fail-closed，不静默删）；
      两边都有但值不同 → ``E_REGISTRY_DRIFT``（不静默覆盖）。

    返回 ``(条目, findings)``。有 findings 时调用方**不得写盘**：这份函数只负责
    把「能不能安全重建」判出来，写与不写由 CLI 决定。
    """
    from .ledger_core import validate_payload

    def _seq(event: dict[str, Any]) -> int:
        value = event.get("seq")
        return value if _is_int(value) else -1

    ordered = sorted(
        (item for item in events if isinstance(item, dict)), key=_seq
    )
    entries: list[dict[str, Any]] = []
    seen: dict[tuple[str, int], dict[str, str]] = {}
    findings: list[dict[str, str]] = []
    for event in ordered:
        if event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict):
            findings.append(_rebuild_finding(
                "E_REGISTRY_ARTIFACT", "/",
                f"seq={event.get('seq')} 的 drawing.validated payload 不是对象",
            ))
            continue
        drawing_id = payload.get("drawing_id")
        revision = payload.get("revision")
        label = (
            f"drawings/{drawing_id}.rev{revision}.json"
            if isinstance(drawing_id, str) and _is_int(revision)
            else "/"
        )
        try:
            validate_payload("drawing.validated", payload)
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            findings.append(_rebuild_finding(
                "E_REGISTRY_ARTIFACT", label,
                f"seq={event.get('seq')} 的事件不是合法 drawing.validated：{exc}",
            ))
            continue
        key = (drawing_id, revision)
        actor = event.get("actor") if isinstance(event.get("actor"), dict) else {}
        prim = [actor[k] for k in ("signed_archive_sha256", "apply_source_sha256", "archive_sha256") if k in actor]
        rev_src = actor.get("reviewed_source_sha256") if "reviewed_source_sha256" in actor else None
        bad_bind = (
            any(not (isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)) for v in prim)
            or (rev_src is not None and not (isinstance(rev_src, str) and len(rev_src) == 64 and all(c in "0123456789abcdef" for c in rev_src)))
            or len(set(prim)) > 1
        )
        bound = prim[0] if prim and not bad_bind else (rev_src if rev_src is not None and not bad_bind else None)
        if bad_bind:
            findings.append(_rebuild_finding("E_REGISTRY_DRIFT", REGISTRY_PATH.as_posix(), f"{drawing_id} rev{revision} 存在非法或冲突的多归档绑定（seq={event.get('seq')}）"))
        if key in seen:
            first = seen[key]
            if (first["drawing_hash"], first["json_hash"], first["prd_hash"]) != (payload["drawing_hash"], payload["json_hash"], payload["prd"]["hash"]):
                findings.append(_rebuild_finding("E_REGISTRY_DRIFT", REGISTRY_PATH.as_posix(), f"{drawing_id} rev{revision} 的 drawing.validated 事件哈希不一致（seq={event.get('seq')}）；同一版本不能有两种内容"))
            elif not bad_bind and first.get("bound_archive") != bound:
                findings.append(_rebuild_finding("E_REGISTRY_DRIFT", REGISTRY_PATH.as_posix(), f"{drawing_id} rev{revision} 的 drawing.validated 归档绑定冲突（seq={event.get('seq')}）"))
            continue
        # 先登记“这个 (id, rev) 的哈希”，再核对产物：第一条坏了时，后面的
        # 同版本事件仍按“重复项”比较，不能换一条新哈希重新当首条。
        seen[key] = {"drawing_hash": payload["drawing_hash"], "json_hash": payload["json_hash"], "prd_hash": payload["prd"]["hash"], "bound_archive": bound}
        _, problem = _artifact_matches(root, payload)
        if problem is not None:
            findings.append(_rebuild_finding("E_REGISTRY_ARTIFACT", label, problem))
            continue
        at = event.get("at")
        if not isinstance(at, str) or not at.strip():
            findings.append(_rebuild_finding("E_REGISTRY_DRIFT", label, f"seq={event.get('seq')} 缺封套 at，无法重建 registry 的登记时间"))
            continue
        entries.append({"drawing_id": payload["drawing_id"], "revision": payload["revision"], "drawing_hash": payload["drawing_hash"], "prd_hash": payload["prd"]["hash"], "at": at})

    try:
        existing = load_registry(root)
    except RuntimeError as exc:
        if allow_corrupt_existing:
            return entries, findings
        findings.append(_rebuild_finding(
            "E_REGISTRY_ARTIFACT", REGISTRY_PATH.as_posix(),
            f"现有 registry 读不了，不能判断孤儿/漂移：{exc}",
        ))
        return entries, findings

    truth = {(entry["drawing_id"], entry["revision"]): entry for entry in entries}
    for entry in existing:
        key = (entry["drawing_id"], entry["revision"])
        current = truth.get(key)
        if current is None:
            findings.append(_rebuild_finding(
                "E_REGISTRY_ORPHAN", REGISTRY_PATH.as_posix(),
                f"{key[0]} rev{key[1]} 在 registry 里有条目，但账本没有对应事件",
            ))
            continue
        if dict(entry) != current:
            changed = sorted(
                key_name
                for key_name in set(entry) | set(current)
                if entry.get(key_name) != current.get(key_name)
            )
            findings.append(_rebuild_finding(
                "E_REGISTRY_DRIFT", REGISTRY_PATH.as_posix(),
                f"{key[0]} rev{key[1]} 的条目与账本不一致：{changed}",
            ))
    return entries, findings


def registry_differences(
    existing: Sequence[dict[str, Any]], entries: Sequence[dict[str, Any]]
) -> list[dict[str, str]]:
    """``--check`` 用：账本有事件、registry 缺条目（可安全补的那种漂移）。"""
    have = {(entry["drawing_id"], entry["revision"]) for entry in existing}
    findings: list[dict[str, str]] = []
    for entry in entries:
        key = (entry["drawing_id"], entry["revision"])
        if key not in have:
            findings.append(_rebuild_finding(
                "E_REGISTRY_DRIFT", REGISTRY_PATH.as_posix(),
                f"{key[0]} rev{key[1]} 账本有事件、registry 缺条目",
            ))
    return findings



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
        (p["milestone"] for p in payloads if isinstance(p.get("milestone"), str) and p["milestone"]),
        None,
    )
    text_block = _registered_text_block(root, drawing_id, revision, data["drawing_hash"])
    if milestone is None and payloads and isinstance(text_block, dict):
        raw_ms = text_block.get("milestone")
        milestone = raw_ms if isinstance(raw_ms, str) and raw_ms else None
    raw_schema = text_block.get("schema") if isinstance(text_block, dict) else None
    schema = raw_schema if isinstance(raw_schema, str) and raw_schema != ARTIFACT_SCHEMA else None
    return {
        "schema": schema,
        "drawing_id": drawing_id,
        "revision": revision,
        "drawing_hash": data["drawing_hash"],
        "tasks": tasks,
        "scope": _scope_from_tasks(tasks),
        "milestone": milestone,
    }


def _registered_text_block(
    root: str | Path, drawing_id: str, revision: int, expected_hash: str
) -> dict[str, Any] | None:
    """从当前 md / ``drawings/archive/<id>.rev<n>.md`` 取与登记 hash 匹配的已注册块。"""
    from .drawing_parse import parse_document

    for path in (
        Path(root) / "drawings" / f"{drawing_id}.md",
        Path(root) / "drawings" / "archive" / f"{drawing_id}.rev{revision}.md",
    ):
        try:
            block, errors = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if block is None or errors:
            continue
        if block.get("drawing_id") != drawing_id or block.get("revision") != revision:
            continue
        try:
            if drawing_hash(block) == expected_hash:
                return block
        except (TypeError, ValueError, KeyError):
            continue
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
