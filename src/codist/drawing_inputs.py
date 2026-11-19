"""装载图纸检查器、里程碑顺序与经账本核验的图纸引用视图。"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any, Iterable, Protocol

from .canonical import sha256_hex
from .drawing_parse import parse_document
from .drawing_registry import load_registry
from .drawing_schema import drawing_hash, is_dict, is_str, items


class _CheckerSpec(Protocol):
    @property
    def module(self) -> str: ...

    @property
    def attr(self) -> str: ...


def load_checker(spec: _CheckerSpec):
    """延迟导入一个检查器；模块不存在或不暴露该函数时返回 ``None``。"""
    try:
        module = importlib.import_module(f".{spec.module}", __package__)
    except ModuleNotFoundError as exc:
        if exc.name in {f"codist.{spec.module}", spec.module}:
            return None
        raise
    function = getattr(module, spec.attr, None)
    return function if callable(function) else None


#: 一次校验最多加载多少个被引用 view（防止引用链失控）。
MAX_REFERENCED_VIEWS = 32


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


def load_milestone_ranks(root: str | Path = ".") -> dict[str, int]:
    """已确认里程碑的先后序号：``docs/plan.milestones.json`` 的 ``after`` 闭包。

    ``@5`` 的 ``ref.reason`` 只允许替代“更早或同里程碑”引用所需的依赖边，所以判据需要
    “谁在前谁在后”。序号 = 该里程碑的祖先个数（``after`` 的传递闭包）；于是
    ``rank(目标) < rank(本图)`` 等价于“目标确实是本图的祖先”，相等即同一里程碑。

    读取是**严格**的：文件读不到、不是合法 JSON、``milestones`` 不是非空数组、条目缺
    ``id``、``id`` 重复、``after`` 不是字符串数组、``after`` 指到未声明的前置、闭包成环、
    或划分不是**全序**（存在两条互不可比的里程碑）——一律返回空表。空表表示“先后不可证”，
    调用方据此拒绝；不在非法输入上猜顺序（codex round11b P2：重复 id 曾让两条里程碑
    拿到相同序号）。
    """
    path = Path(root) / "docs" / "plan.milestones.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    raw = data.get("milestones") if is_dict(data) else None
    if not isinstance(raw, list) or not raw:
        return {}
    after: dict[str, list[str]] = {}
    for item in raw:
        if not is_dict(item) or not is_str(item.get("id")):
            return {}
        milestone = item["id"]
        if not milestone.strip() or milestone in after:
            return {}
        dependencies = item.get("after")
        if not isinstance(dependencies, list):
            return {}
        deps: list[str] = []
        for dep in dependencies:
            if not is_str(dep) or not dep.strip():
                return {}
            deps.append(dep)
        after[milestone] = deps
    for deps in after.values():
        if any(dep not in after for dep in deps):
            return {}
    ancestors: dict[str, set[str]] = {}
    for milestone in after:
        seen: set[str] = set()
        pending = list(after[milestone])
        while pending:
            dep = pending.pop()
            if dep in seen:
                continue
            seen.add(dep)
            pending.extend(after.get(dep, []))
        if milestone in seen:
            return {}  # 环：先后不可判
        ancestors[milestone] = seen
    ordered = list(after)
    for index, left in enumerate(ordered):
        for right in ordered[index + 1:]:
            if right not in ancestors[left] and left not in ancestors[right]:
                return {}  # 全序不成立（并列里程碑）：先后不可证
    return {milestone: len(ancestors[milestone]) for milestone in ordered}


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


def _read_markdown_block(path: Path) -> dict[str, Any] | None:
    raw = _read_bytes(path)
    if raw is None:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeError:
        return None
    try:
        parsed, findings = parse_document(text)
    except (ValueError, TypeError):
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
    wiring；快照不存在就不猜（``E_ENTRY_REF_RESOLUTION`` 照旧拒绝不可证的引用）。
    """
    block = _read_markdown_block(
        root / HISTORICAL_DRAWINGS / f"{drawing_id}.rev{revision}.md"
    )
    if block is None or block.get("revision") != revision:
        return None
    return block


def _parse_json(raw: bytes | None) -> Any:
    if raw is None:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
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
    所以这不是“拿文本猜契约”，而是同一份已注册内容的可核验副本。
    """
    markdown = _read_markdown_block(root / "drawings" / f"{drawing_id}.md")
    contract = markdown
    if contract is None or contract.get("revision") != revision:
        contract = _read_historical_block(root, drawing_id, revision)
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
    content["handover"] = _trusted_handover(markdown, index, drawing_id)
    return content


def _trusted_handover(
    markdown: dict[str, Any] | None,
    index: dict[tuple[str, int], list[dict[str, Any]]],
    expected_drawing_id: str,
) -> list[dict[str, Any]]:
    """只取“这张被引用图自己的、已注册的”md 机器块里的 ``handover``。

    先要求 ``markdown.drawing_id == expected_drawing_id``（md 身份必须与被引用图
    绑定：把别的已注册块的正文塞进来也不算），再核它自身 ``(id, rev)`` 的注册事件
    与 hash；未注册草稿或别人的块一律 ``[]``。
    """
    if markdown is None or markdown.get("drawing_id") != expected_drawing_id:
        return []
    drawing_id, revision = markdown.get("drawing_id"), markdown.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
        return []
    if not _block_authentic(markdown, index.get((drawing_id, revision), [])):
        return []
    return items(markdown.get("handover"))
