"""属主派生、声明目标判定与仓库级 ``OWNERS`` 表（REQ-61 / AC-78）。

写权按 AC-78 rev11：路径等于模块 ``path_prefix`` **且**该图在 ``modules`` 里声明了该
模块 → 该模块；``authority_of`` 只作引用，不授予写权。六条有序规则（命中即止）：

1. 注册产物里的移交记录（机器块 ``handover``，REQ-73）：承接图**已注册**才生效，
   同一模块后写的覆盖先写的；源码里不再有移交常量（DEC-01 的继任者）；
2. 本图模块声明（无移交且两图都声明同一模块 → ``E_OWNER_DUPLICATE``）；
3. 模块测试最长前缀（模块集合取已注册图纸并集）；
4. 仓库级 ``OWNERS.json``（一文件一属主、``reason`` 必填）；
5. 校验器产物（``OWNERS.json``、``drawings/**``、``ledger/**``、``docs/plan.milestones.json``）；
6. 任务产物（``created`` / ``writes``）；
7. 都不中 → ``E_OWNER_UNKNOWN``。

``check_registration(block, findings)`` 只判不写；写盘只在 ``write_owners``。
本模块是 io 层：读注册表、图纸与 ``OWNERS.json``，不碰账本。
"""

from __future__ import annotations

import ast
import fnmatch
import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Iterable, Sequence

from .canonical import canonical_bytes
from . import drawing_archive, ledger_store
from .declarations import drawing_hash
from .drawing_codes import drawing_finding
from .drawing_parse import parse_document
from .drawing_registry import load_registry

OWNERS_FILE = "OWNERS.json"
OWNERS_SCHEMA = "codist/owners@1"
VALIDATOR_PATHS = frozenset({OWNERS_FILE, "docs/plan.milestones.json"})
VALIDATOR_PREFIXES = ("drawings/", "ledger/")
MATERIALIZE_PREFIXES = ("tests/fixtures/", "dispatch/")

# REQ-73：移交是**注册产物里的数据**，源码不再保有移交常量。每个图在机器块里写
# ``handover[]``（模块 → 承接图/任务、capability_ref），承接图注册后才生效；同一模块
# 后写的条目覆盖先写的。生效条件故意用“承接图在已注册集合里”，这样迁移任务能在承接图
# 存在之前改自己的模块，而承接图一注册，属主立即改指它（单点移交不再自锁）。
HANDOVER_FIELDS = ("module", "to_drawing", "to_task", "capability_ref")
DRAWING_ID_RE = re.compile(r"^DRW-\d{4}$")
TASK_ID_RE = re.compile(r"^T\d{2}$")


@dataclass(frozen=True, slots=True)
class Handover:
    """一条移交记录；``capability_ref`` 是授权出处（不能是空话）。"""

    module: str
    to_drawing: str
    to_task: str
    capability_ref: str


def handover_entries(block: dict[str, Any]) -> tuple[Handover, ...]:
    """机器块里的移交条目；形状不对的条目跳过（由 ``handover_issues`` 报错）。"""
    raw = block.get("handover")
    result: list[Handover] = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        values = [item.get(name) for name in HANDOVER_FIELDS]
        if all(isinstance(value, str) and value.strip() for value in values):
            result.append(Handover(*(value.strip() for value in values)))
    return tuple(result)


def registered_ids(root: str | Path = ".") -> set[str]:
    """注册表里的图号：移交的“承接图已注册”按它判，不看工作树当前内容。"""
    return {entry["drawing_id"] for entry in load_registry(root)
            if isinstance(entry.get("drawing_id"), str)}


def _closing_task(block: dict[str, Any]) -> str | None:
    """本图的收口任务：最后一个 integration，否则最后一个任务。"""
    tasks = [
        task for task in (block.get("tasks") if isinstance(block.get("tasks"), list) else [])
        if isinstance(task, dict) and isinstance(task.get("task_id"), str)
    ]
    if not tasks:
        return None
    integrations = [task for task in tasks if task.get("kind") == "integration"]
    return (integrations[-1] if integrations else tasks[-1]).get("task_id")


def _settled_sources(
    blocks: Sequence[dict[str, Any]], root: str | Path, events: Sequence[dict[str, Any]] | None = None,
) -> set[str] | None:
    """收口事实已成立的图集合；无法读取账本时返回 ``None``（不额外过滤）。

    收口事实有两种：所在里程碑已有 ``milestone.closed``，或本图收口任务已有
    ``task.accepted``。REQ-73 的“收口任务未完成前不得移交写权”按它过滤 handover，
    不按“有没有写过 handover 字段”猜。
    """
    if events is None:
        ledger_dir = Path(root) / "ledger"
        if not ledger_dir.exists() or ledger_store.empty_skeleton(root):
            return None  # 没有账本事实可判：保持旧口径，不额外过滤
        try:
            events = ledger_store.Ledger(root).verified_events()
        except (ledger_store.LedgerError, OSError, ValueError, RuntimeError):
            # 账本目录存在（含只剩 archive）但不可验证 = fail-closed。
            return set()
    if not events:
        return set()
    closed_milestones = {
        event["payload"].get("milestone_id")
        for event in events
        if isinstance(event, dict)
        and event.get("type") == "milestone.closed"
        and isinstance(event.get("payload"), dict)
    }
    settled: set[str] = set()
    for block in blocks:
        drawing_id = block.get("drawing_id")
        if not isinstance(drawing_id, str):
            continue
        milestone = block.get("milestone")
        if not isinstance(milestone, str):
            # 合成/迁移夹具没有 milestone：没有可判的里程碑事实，保持旧口径。
            settled.add(drawing_id)
            continue
        if milestone in closed_milestones:
            settled.add(drawing_id)
            continue
        closing = _closing_task(block)
        if closing is None:
            settled.add(drawing_id)
            continue
        for event in events:
            if not isinstance(event, dict) or event.get("type") != "task.accepted":
                continue
            payload = event.get("payload")
            if not isinstance(payload, dict) or payload.get("task_id") != closing:
                continue
            if payload.get("drawing_id") in (None, drawing_id):
                settled.add(drawing_id)
                break
    return settled


def handover_map(
    blocks: Sequence[dict[str, Any]], *, candidate: str | None = None,
    registered: Iterable[str] | None = None,
    sources: Iterable[str] | None = None,
) -> dict[str, Handover]:
    """模块 → 生效条目：承接图必须在已注册集合里（或本次注册的候选图）。

    ``blocks`` 是已注册图纸的最新块；``candidate`` 是正在注册的 drawing_id，用于让
    “本次注册就会生效”的条目参与判定，否则承接图自己注册时会被判成重复声明。
    ``sources`` 给定时，只有集合里的声明图能生效（收口事实未成立的图不移交写权）。
    """
    active = set(registered or ())
    active |= {block.get("drawing_id") for block in blocks
               if isinstance(block.get("drawing_id"), str)}
    if isinstance(candidate, str):
        active.add(candidate)
    source_ok = set(sources) if sources is not None else None
    result: dict[str, Handover] = {}
    for block in blocks:
        drawing_id = block.get("drawing_id")
        for entry in handover_entries(block):
            self_handover = entry.to_drawing == drawing_id
            if entry.to_drawing in active and (self_handover or source_ok is None or drawing_id in source_ok):
                result[entry.module] = entry
    return result


def handover_issues(
    block: dict[str, Any], blocks: Sequence[dict[str, Any]] | None = None
) -> list[Issue]:
    """移交条目的形状与目标判定；注册时与跨图重复声明一起跑。"""
    issues: list[Issue] = []
    raw = block.get("handover")
    if raw is None:
        return issues
    if not isinstance(raw, list):
        return [Issue("E_TYPE_MISMATCH", "/handover", 0, "handover 必须是数组")]
    drawing_id = block.get("drawing_id")
    declared = modules_of(block)
    others = [other for other in (blocks or []) if other is not block]
    targets = {str(other.get("drawing_id")): other for other in others}
    if isinstance(drawing_id, str):
        targets[drawing_id] = block
    seen: set[tuple[str, str, str]] = set()
    for index, item in enumerate(raw):
        path = f"/handover/{index}"
        if not isinstance(item, dict):
            issues.append(Issue("E_TYPE_MISMATCH", path, 0, "handover 条目必须是对象"))
            continue
        for name in HANDOVER_FIELDS:
            if name not in item:
                issues.append(Issue("E_FIELD_MISSING", f"{path}/{name}", 0,
                                    f"移交条目缺 {name}"))
            elif not isinstance(item[name], str) or not item[name].strip():
                issues.append(Issue("E_TYPE_MISMATCH", f"{path}/{name}", 0,
                                    f"{name} 必须是非空字符串"))
        module = item.get("module")
        target_drawing, target_task = item.get("to_drawing"), item.get("to_task")
        if isinstance(target_drawing, str) and not DRAWING_ID_RE.match(target_drawing):
            issues.append(Issue("E_ID_FORMAT", f"{path}/to_drawing", 0,
                                f"承接图 id 必须是 DRW-0001 形状：{target_drawing}"))
        if isinstance(target_task, str) and not TASK_ID_RE.match(target_task):
            issues.append(Issue("E_ID_FORMAT", f"{path}/to_task", 0,
                                f"承接任务 id 必须是 T01 形状：{target_task}"))
        if isinstance(module, str) and module not in declared:
            issues.append(Issue("E_OWNER_UNKNOWN", f"{path}/module", 0,
                                f"移交的模块 {module} 不在本图 modules 里；移交只能交出自己声明的模块"))
        target_block = targets.get(target_drawing) if isinstance(target_drawing, str) else None
        if target_block is not None and isinstance(target_task, str):
            known = {task.get("task_id") for task in target_block.get("tasks") or []
                     if isinstance(task, dict)}
            if target_task not in known:
                issues.append(Issue("E_OWNER_UNKNOWN", f"{path}/to_task", 0,
                                    f"承接任务 {target_drawing}/{target_task} 不存在"))
        key = (str(module), str(target_drawing), str(target_task))
        if key in seen:
            issues.append(Issue("E_OWNER_DUPLICATE", path, 0,
                                f"同一条移交写了两遍：{module} → {target_drawing}/{target_task}"))
        seen.add(key)
    return issues


class _SelfHandover(Mapping[str, tuple[str, str]]):
    """只读视图：各图“自持”的条目（承接图就是声明图），保留 DEC-01 的旧读法。

    它不参与属主派生（派生走 ``handover_map``），只是给既有收据与文档一个可核对的入口。
    """

    def __init__(self, root: str | Path = ".") -> None:
        self._root = root

    def _table(self) -> dict[str, tuple[str, str]]:
        table: dict[str, tuple[str, str]] = {}
        for block in _latest_blocks(self._root):
            for entry in handover_entries(block):
                if entry.to_drawing == block.get("drawing_id"):
                    table[entry.module] = (entry.to_drawing, entry.to_task)
        return table

    def __getitem__(self, key: str) -> tuple[str, str]:
        return self._table()[key]

    def __iter__(self):
        return iter(self._table())

    def __len__(self) -> int:
        return len(self._table())

    def __repr__(self) -> str:
        return f"HANDOVER{self._table()!r}"


HANDOVER: Mapping[str, tuple[str, str]] = _SelfHandover()

# ``writes`` 只许认领模块与模块测试认领不到的路径（AC-78）。
WRITES_FORBIDDEN = (
    (re.compile(r"^src/"), "src/ 下的文件必须按模块声明派生，不许用 writes"),
    (re.compile(r"^tests/test_[^/]+\.py$"), "tests/test_*.py 必须按规则③（模块测试）派生，不许用 writes"),
)


@dataclass(frozen=True, slots=True)
class Issue:
    """一条待格式化的判定；码名只取码表里已登记的。"""

    code: str
    path: str
    line: int
    detail: str


@dataclass(frozen=True, slots=True)
class OwnerEntry:
    path: str
    owner: str
    reason: str


@dataclass(frozen=True, slots=True)
class Owner:
    """派生结果：``name`` 是任务 id、``DRW-xxxx/Tyy`` 或 ``validator``。"""

    rule: int
    kind: str
    name: str
    module: str = ""
    drawing: str = ""


class OwnershipError(ValueError):
    """属主派生失败；``code`` 是 ``E_OWNER_UNKNOWN`` 或 ``E_OWNER_DUPLICATE``。"""

    def __init__(self, code: str, path: str, detail: str) -> None:
        super().__init__(f"{code} {path}: {detail}")
        self.code, self.path, self.detail = code, path, detail


# ---------------------------------------------------------------- 路径与模块


def relative_path(value: Any, *, allow_dir: bool = False) -> str:
    """仓库相对 POSIX 路径；目录条目保留尾斜杠，绝对路径 / 盘符 / ``..`` 一律拒绝。"""
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError("路径必须是非空相对路径")
    text = value.replace("\\", "/")
    if text.endswith("/") and not allow_dir:
        raise ValueError("该声明不接受目录条目（目录条目以 / 结尾）")
    body = text.rstrip("/")
    if not body:
        raise ValueError("路径必须指向文件或目录")
    if PurePosixPath(body).is_absolute() or PureWindowsPath(body).drive or ".." in body.split("/"):
        raise ValueError("路径不得为绝对路径或含 ..")
    normalized = PurePosixPath(body).as_posix()
    if normalized == ".":
        raise ValueError("路径必须指向文件或目录")
    return normalized + ("/" if text.endswith("/") else "")


def matches(entry: str, path: str) -> bool:
    """目录条目覆盖子树（相似前缀不算）；文件条目只匹配自身。"""
    return path.startswith(entry) if entry.endswith("/") else path == entry


def is_forbidden(path: str, patterns: Sequence[str]) -> bool:
    probe = path.rstrip("/")
    return any(
        fnmatch.fnmatchcase(probe, pattern)
        or (pattern.endswith("/**") and (probe == pattern[:-3] or probe.startswith(pattern[:-3] + "/")))
        for pattern in patterns
    )


def module_test_name(path: str) -> str | None:
    """``tests/test_<模块>.py`` / ``tests/test_<模块>_*.py`` → ``<模块>`` 的候选名。"""
    if not path.startswith("tests/test_") or not path.endswith(".py") or "/" in path[len("tests/"):]:
        return None
    return path[len("tests/test_"):-3]


def modules_of(block: dict[str, Any]) -> dict[str, str]:
    """模块 id → path_prefix；形状不对的条目跳过，由结构检查负责报错。"""
    architecture = block.get("architecture")
    raw = architecture.get("modules") if isinstance(architecture, dict) else None
    result: dict[str, str] = {}
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            try:
                result[item["id"]] = relative_path(item.get("path_prefix"), allow_dir=True)
            except ValueError:
                pass
    return result


def task_modules(task: dict[str, Any]) -> tuple[str, ...]:
    """``authority_of`` 里的模块名（引用，不是写权）。"""
    declarations = task.get("declarations")
    values = declarations.get("authority_of") if isinstance(declarations, dict) else None
    result: list[str] = []
    for value in values if isinstance(values, list) else []:
        if isinstance(value, str) and "#" in value and not value.startswith("entrypoint:"):
            module = value.split("#", 1)[0]
            if module:
                result.append(module)
    return tuple(result)


def module_claims(block: dict[str, Any]) -> dict[str, tuple[str, ...]]:
    """模块 → 声明它的任务 id；同一模块被两个任务声明即属主冲突。"""
    tasks = block.get("tasks")
    result: dict[str, list[str]] = {}
    for position, task in enumerate(tasks if isinstance(tasks, list) else []):
        if not isinstance(task, dict):
            continue
        label = task.get("task_id") if isinstance(task.get("task_id"), str) else f"#{position}"
        for module in task_modules(task):
            result.setdefault(module, []).append(label)
    return {module: tuple(labels) for module, labels in result.items()}


def task_label(block: dict[str, Any], task: dict[str, Any]) -> str | None:
    drawing_id, task_id = block.get("drawing_id"), task.get("task_id")
    return f"{drawing_id}/{task_id}" if isinstance(drawing_id, str) and isinstance(task_id, str) else None


def _declared(task: dict[str, Any], name: str) -> tuple[str, ...]:
    declarations = task.get("declarations")
    raw = declarations.get(name) if isinstance(declarations, dict) else None
    result: list[str] = []
    for item in raw if isinstance(raw, list) else []:
        try:
            result.append(relative_path(item.get("path") if isinstance(item, dict) else item,
                                        allow_dir=True))
        except ValueError:
            pass
    return tuple(result)


def owner_entries(block: dict[str, Any]) -> tuple[OwnerEntry, ...]:
    """把各任务的 ``owners`` 声明并成仓库级表；形状错误由 ``owner_issues`` 报。"""
    tasks = block.get("tasks")
    result: list[OwnerEntry] = []
    for task in tasks if isinstance(tasks, list) else []:
        declarations = task.get("declarations") if isinstance(task, dict) else None
        raw = declarations.get("owners") if isinstance(declarations, dict) else None
        for item in raw if isinstance(raw, list) else []:
            if not isinstance(item, dict):
                continue
            try:
                path = relative_path(item.get("path"), allow_dir=True)
            except ValueError:
                continue
            result.append(OwnerEntry(
                path,
                item.get("owner") if isinstance(item.get("owner"), str) else "",
                item.get("reason") if isinstance(item.get("reason"), str) else "",
            ))
    return tuple(result)


def owner_issues(entries: Sequence[OwnerEntry]) -> list[Issue]:
    """表结构：一文件一属主、owner 与 reason 必填。"""
    issues: list[Issue] = []
    seen: dict[str, str] = {}
    for entry in entries:
        if not entry.owner:
            issues.append(Issue("E_OWNER_UNKNOWN", entry.path, 0, "OWNERS 条目缺 owner"))
        if not entry.reason.strip():
            issues.append(Issue("E_OWNER_UNKNOWN", entry.path, 0, "OWNERS 条目必须写非空 reason"))
        if entry.path in seen:
            issues.append(Issue("E_OWNER_DUPLICATE", entry.path, 0,
                                f"同一路径有两个属主：{seen[entry.path]} 与 {entry.owner}"))
        else:
            seen[entry.path] = entry.owner
    return issues


def load_owners(root: str | Path = ".") -> tuple[OwnerEntry, ...]:
    """读仓库根 ``OWNERS.json``；缺失视为空表，格式错误按 RuntimeError 拒绝。"""
    path = Path(root) / OWNERS_FILE
    if not path.exists():
        return ()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"{OWNERS_FILE} 不是合法 JSON") from exc
    if not isinstance(data, dict) or data.get("schema") != OWNERS_SCHEMA:
        raise RuntimeError(f"{OWNERS_FILE} schema 必须是 {OWNERS_SCHEMA}")
    raw = data.get("entries")
    if not isinstance(raw, list):
        raise RuntimeError(f"{OWNERS_FILE} entries 必须是数组")
    result: list[OwnerEntry] = []
    for item in raw:
        if not isinstance(item, dict):
            raise RuntimeError(f"{OWNERS_FILE} 条目必须是对象")
        try:
            path_text = relative_path(item.get("path"), allow_dir=True)
        except ValueError as exc:
            raise RuntimeError(f"{OWNERS_FILE} 含非法路径") from exc
        result.append(OwnerEntry(
            path_text,
            item.get("owner") if isinstance(item.get("owner"), str) else "",
            item.get("reason") if isinstance(item.get("reason"), str) else "",
        ))
    return tuple(result)


# ------------------------------------------------------------ 已注册图纸视图


def _latest_blocks(root: str | Path) -> list[dict[str, Any]]:
    """已注册图纸（registry 顺序、每图取最新 revision）。

    REQ-73 要求“只读已注册产物”，所以这里不只比 revision：机器块的
    ``drawing_hash`` 必须等于注册表里那一条的哈希。同一版号在注册后被改写
    （没重新注册）的块因此不算已注册，也不会改变写权。
    """
    latest: dict[str, int] = {}
    hashes: dict[tuple[str, int], str] = {}
    order: list[str] = []
    for entry in load_registry(root):
        drawing_id, revision = entry.get("drawing_id"), entry.get("revision")
        if not isinstance(drawing_id, str) or not isinstance(revision, int):
            continue
        if drawing_id not in latest:
            order.append(drawing_id)
        latest[drawing_id] = max(latest.get(drawing_id, revision), revision)
        if isinstance(entry.get("drawing_hash"), str):
            hashes[(drawing_id, revision)] = entry["drawing_hash"]
    blocks: list[dict[str, Any]] = []
    for drawing_id in order:
        path = Path(root) / "drawings" / f"{drawing_id}.md"
        if not path.is_file():
            continue
        try:
            block, errors = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or errors or block.get("revision") != latest[drawing_id]:
            continue
        registered = hashes.get((drawing_id, latest[drawing_id]))
        try:
            current = drawing_hash(block)
        except (TypeError, ValueError, KeyError):
            continue
        if registered is not None and registered != current:
            continue
        blocks.append(block)
    return blocks


def registered_blocks(root: str | Path = ".") -> list[dict[str, Any]]:
    """已注册图纸（registry 顺序、每图取最新 revision）。"""
    return _latest_blocks(root)


@dataclass(frozen=True, slots=True)
class RepoIndex:
    """仓库里“有主”的路径集合，用于区分 ``E_SCOPE_DRIFT`` 与 ``E_OWNER_UNKNOWN``。"""

    prefixes: tuple[str, ...] = ()
    modules: tuple[str, ...] = ()
    paths: frozenset[str] = frozenset()

    def owns(self, path: str) -> bool:
        return (any(matches(prefix, path) for prefix in self.prefixes)
                or _test_owner_name(path, self.modules) is not None
                or any(matches(entry, path) for entry in self.paths))


def _test_owner_name(path: str, modules: Iterable[str]) -> str | None:
    name = module_test_name(path)
    if name is None:
        return None
    for module in sorted(set(modules), key=lambda item: (-len(item), item)):
        if name == module or name.startswith(module + "_"):
            return module
    return None


def repo_index(root: str | Path = ".") -> RepoIndex:
    """从已注册图纸与 ``OWNERS.json`` 汇总有主路径；缺文件时返回空索引。"""
    prefixes: list[str] = []
    modules: list[str] = []
    paths: set[str] = set()
    for block in _latest_blocks(root):
        prefixes.extend(modules_of(block).values())
        modules.extend(modules_of(block))
        tasks = block.get("tasks")
        for task in tasks if isinstance(tasks, list) else []:
            for name in ("created", "writes"):
                paths.update(_declared(task, name))
    paths.update(entry.path for entry in load_owners(root))
    return RepoIndex(tuple(prefixes), tuple(modules), frozenset(paths))


# ---------------------------------------------------------------- 属主派生


def _mine(block: dict[str, Any], task: dict[str, Any], module: str) -> bool:
    """该任务是否拥有这个模块：真实任务比 task_id，合成任务比 authority 符号。"""
    if task_label(block, task) is not None:
        # @1 旧图可能有两个任务引用同一模块（DEC-03 只读兼容）；冲突由
        # check_registration 在声明了 owners 的图上判。
        return task.get("task_id") in module_claims(block).get(module, ())
    return module in task_modules(task)


def _candidates(blocks: Sequence[dict[str, Any]], path: str) -> list[tuple[str, str, str]]:
    """(drawing_id, module, task)；每个图取最长前缀，避免嵌套模块重复计数。"""
    result: list[tuple[str, str, str]] = []
    for block in blocks:
        best: tuple[str, str] | None = None
        for module, prefix in modules_of(block).items():
            if matches(prefix, path) and (best is None or len(prefix) > len(best[1])):
                best = (module, prefix)
        if best is None:
            continue
        claims = module_claims(block).get(best[0], ())
        if len(set(claims)) > 1:
            raise OwnershipError("E_OWNER_DUPLICATE", path,
                                 f"模块 {best[0]} 被多个任务声明：{' / '.join(claims)}")
        if claims:
            result.append((str(block.get("drawing_id")), best[0], claims[0]))
    return result


def _module_candidates(documents: Sequence[dict[str, Any]], module: str) -> list[tuple[str, str, str]]:
    """按模块 id 找属主（模块测试用）；跨图无移交时保留全部候选。"""
    result: list[tuple[str, str, str]] = []
    for block in documents:
        if module not in modules_of(block):
            continue
        claims = module_claims(block).get(module, ())
        if len(set(claims)) > 1:
            raise OwnershipError("E_OWNER_DUPLICATE", module, "同一模块被多个任务声明")
        if claims:
            result.append((str(block.get("drawing_id")), module, claims[0]))
    return result


def owner_of(drawing_id: str, path: str, *, root: str | Path = ".",
             blocks: Sequence[dict[str, Any]] | None = None,
             owners: Sequence[OwnerEntry] | None = None) -> Owner:
    """图纸作用域下的属主派生；未命中抛 ``OwnershipError``。"""
    path = relative_path(path)
    documents = list(blocks) if blocks is not None else _latest_blocks(root)
    handed = handover_map(
        documents,
        registered=registered_ids(root),
        sources=_settled_sources(documents, root),
    )
    candidates = _candidates(documents, path)
    if candidates:
        for _, module, _task in candidates:
            entry = handed.get(module)
            if entry is not None:
                return Owner(1, "module", entry.to_task, module, entry.to_drawing)
        if len(candidates) > 1:
            names = " / ".join(f"{item[0]}::{item[1]}" for item in candidates)
            raise OwnershipError("E_OWNER_DUPLICATE", path, f"两图都声明同一模块：{names}")
        drawing, module, task = candidates[0]
        return Owner(2, "module", task, module, drawing)

    modules = tuple(item for block in documents for item in modules_of(block))
    if module_test_name(path) is not None:
        module = _test_owner_name(path, modules)
        if module is not None:
            entry = handed.get(module)
            if entry is not None:
                return Owner(1, "test", entry.to_task, module, entry.to_drawing)
            found = _module_candidates(documents, module)
            if found:
                if len(found) > 1:
                    raise OwnershipError("E_OWNER_DUPLICATE", path, "模块测试的模块有两个属主")
                owner = found[0]
                return Owner(3, "test", owner[2], module, owner[0])

    for entry in owners if owners is not None else load_owners(root):
        if matches(entry.path, path):
            return Owner(4, "owners", entry.owner)
    if is_validator_path(path) is not None:
        return Owner(5, "validator", "validator")

    artifacts: dict[str, tuple[str, str]] = {}
    for block in documents:
        drawing = block.get("drawing_id")
        for task in block.get("tasks") if isinstance(block.get("tasks"), list) else []:
            for declared in ("created", "writes"):
                if any(matches(entry, path) for entry in _declared(task, declared)):
                    label = task_label(block, task)
                    if label is not None:
                        artifacts[label] = (str(drawing), label)
    if len(artifacts) == 1:
        drawing, label = next(iter(artifacts.values()))
        return Owner(6, "task", label, "", drawing)
    if len(artifacts) > 1:
        raise OwnershipError("E_OWNER_DUPLICATE", path, "同一路径被多个任务声明为产物")
    raise OwnershipError("E_OWNER_UNKNOWN", path,
                         "路径不属于任何模块、模块测试、OWNERS 条目或任务产物")


# ------------------------------------------------------------ 声明形状与目标


def _declaration_list(task: dict[str, Any], name: str) -> list[Any]:
    declarations = task.get("declarations")
    raw = declarations.get(name) if isinstance(declarations, dict) else []
    return raw if isinstance(raw, list) else []


def is_validator_path(path: str) -> str | None:
    """校验器产物的规范化名字；不是时返回 ``None``。"""
    probe = path.rstrip("/")
    if probe in VALIDATOR_PATHS:
        return probe
    for prefix in VALIDATOR_PREFIXES:
        if probe == prefix.rstrip("/") or probe.startswith(prefix):
            return prefix.rstrip("/")
    return None


def _line_ranges(entry: dict[str, Any]) -> list[tuple[int, int]]:
    raw = entry.get("lines")
    if isinstance(raw, str):
        raw = [raw]
    result: list[tuple[int, int]] = []
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, int) and item > 0:
            result.append((item, item))
            continue
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", item.strip()) if isinstance(item, str) else None
        if match is None:
            continue
        start, end = int(match.group(1)), int(match.group(2) or match.group(1))
        if start > 0 and end >= start:
            result.append((start, end))
    return result


def _in_ranges(entry: dict[str, Any], line: int, text: str) -> bool:
    ranges = _line_ranges(entry)
    if ranges:
        return any(start <= line <= end for start, end in ranges)
    fields = entry.get("fields")
    return isinstance(fields, list) and any(
        isinstance(field, str) and field and field in text for field in fields)


def owner_label(owner: Owner) -> str:
    """属主的全局标签：``DRW-xxxx/Tyy``、``validator``；rule⑥ 的 name 已是标签。"""
    if owner.name == "validator":
        return "validator"
    if "/" in owner.name:
        return owner.name
    return f"{owner.drawing}/{owner.name}" if owner.drawing else owner.name


def _global_owner_drift(
    path: str,
    line: int,
    block: dict[str, Any],
    task: dict[str, Any],
    blocks: Sequence[dict[str, Any]] | None,
    owners: Sequence["OwnerEntry"],
    changes: Sequence[Any],
    *,
    root: str | Path = ".",
) -> Issue | None:
    """按全局属主（所有已注册图 + OWNERS 表）判路径；只看路径，不看本图声明。"""
    if not blocks:
        return None
    drawing_id = block.get("drawing_id")
    label = task_label(block, task)
    if not isinstance(drawing_id, str) or label is None:
        return None
    try:
        owner = owner_of(drawing_id, path, blocks=blocks, owners=owners, root=root)
    except OwnershipError as exc:
        if exc.code == "E_OWNER_DUPLICATE" and "两图都声明" in exc.detail:
            return _drift(path, line, f"全局属主冲突：{exc.detail}", changes,
                          code="E_OWNER_DUPLICATE")
        return None
    if owner.name == "validator":
        return None
    global_label = owner_label(owner)
    if global_label == label:
        return None
    if owner.rule == 1:
        detail = f"该路径已移交，现属主是 {global_label}；旧图任务不能改"
    else:
        detail = f"该路径的全局属主是 {global_label}，不是本任务"
    return _drift(path, line, detail, changes)


def _check_writes_target(path: str, label: str | None, module_prefixes: Sequence[str],
                         owners: Sequence["OwnerEntry"], issues: list[Issue]) -> None:
    for pattern, reason in WRITES_FORBIDDEN:
        if pattern.match(path):
            issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0, reason))
            return
    if any(matches(prefix, path) for prefix in module_prefixes):
        issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                            "该路径是模块 path_prefix，必须按模块声明派生，不许用 writes"))
        return
    if is_validator_path(path) is not None:
        issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                            "校验器产物没有任务属主，不许用 writes 认领"))
        return
    # 目录前缀会覆盖整棵子树：OWNERS 表里别人拥有的具体文件也落进来（F3）。
    for entry in owners:
        if matches(path, entry.path) and entry.owner != label:
            issues.append(Issue(
                "E_SCOPE_DECL_INVALID", path, 0,
                f"writes 的目录前缀覆盖了 {entry.owner} 拥有的 {entry.path}；不能吃掉别人的文件"))


def _check_created_global(
    path: str,
    label: str | None,
    block: dict[str, Any],
    blocks: Sequence[dict[str, Any]] | None,
    owners: Sequence[OwnerEntry],
    issues: list[Issue],
    baseline: frozenset[str] | None = None,
    *,
    root: str | Path = ".",
) -> None:
    """``created`` 的目标按全局属主判：已移交或已有别人的属主即拒（F2 的声明面）。"""
    if not blocks or label is None:
        return
    directory = path if path.endswith("/") else ""
    # 目录条目按路径名查属主；逐文件判定仍由 judge_file 的 matches 兜住（R1 / ruling-r1）。
    probe = path.rstrip("/")
    drawing_id = block.get("drawing_id")
    if not isinstance(drawing_id, str):
        return
    if directory and baseline is not None:
        # 目录声明的副作用是覆盖既有文件：基线里被它盖住、且属主不是本任务的，一律拒（F4）。
        for covered in sorted(baseline):
            if not covered.startswith(directory):
                continue
            try:
                covered_owner = owner_of(
                    drawing_id, covered, blocks=blocks, owners=owners, root=root
                )
            except OwnershipError as exc:
                if exc.code == "E_OWNER_DUPLICATE" and "两图都声明" in exc.detail:
                    issues.append(Issue(
                        "E_OWNER_DUPLICATE", covered, 0,
                        f"目录 created 覆盖的 {covered} 属主冲突：{exc.detail}"))
                continue
            if covered_owner.name == "validator" or owner_label(covered_owner) == label:
                continue
            issues.append(
                Issue(
                    "E_SCOPE_DECL_INVALID",
                    path,
                    0,
                    f"目录 created 覆盖了 {owner_label(covered_owner)} 的既有路径 {covered}",
                )
            )
    try:
        owner = owner_of(drawing_id, probe, blocks=blocks, owners=owners, root=root)
    except OwnershipError as exc:
        if exc.code == "E_OWNER_DUPLICATE" and "两图都声明" in exc.detail:
            issues.append(Issue(
                "E_OWNER_DUPLICATE", path, 0,
                f"created 的目标属主冲突：{exc.detail}"))
        return
    if owner.name == "validator":
        return
    global_label = owner_label(owner)
    if global_label == label:
        return
    if owner.rule == 1:
        detail = f"created 的目标已移交，现属主是 {global_label}"
    else:
        detail = f"created 的目标全局属主是 {global_label}，不是本任务"
    issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0, detail))


def declaration_issues(block: dict[str, Any], task: dict[str, Any], *,
                       owners: Sequence[OwnerEntry] = (),
                       baseline: frozenset[str] | None = None,
                       blocks: Sequence[dict[str, Any]] | None = None,
                       root: str | Path = ".") -> list[Issue]:
    """规则⑤ 的声明形状与目标判定；只判本任务自己的声明。

    ``blocks`` 给定时按**全局属主**判：声明在别人（含已移交）的路径上报
    ``E_SCOPE_DECL_INVALID``。``import_only`` 是旧图的迁移通道，不参与全局判定。
    """
    issues: list[Issue] = []
    declarations = task.get("declarations")
    if not isinstance(declarations, dict):
        return issues
    patterns = block.get("forbidden")
    forbidden = [item for item in patterns if isinstance(item, str)] if isinstance(patterns, list) else []
    label = task_label(block, task)
    module_prefixes = tuple(modules_of(block).values())

    def check_path(name: str, value: Any, *, reasoned: bool = True) -> str | None:
        try:
            path = relative_path(value.get("path") if isinstance(value, dict) else value,
                                 allow_dir=True)
        except ValueError:
            issues.append(Issue("E_SCOPE_DECL_INVALID", f"declarations.{name}", 0,
                                f"{name} 必须是非空相对路径，不能含 .."))
            return None
        if is_forbidden(path, forbidden):
            issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0, f"{name} 命中 forbidden 路径"))
        if reasoned and isinstance(value, dict):
            reason = value.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                                    f"{name} 的每一条都必须写非空 reason"))
        return path

    raw_imports = declarations.get("import_only", [])
    if not isinstance(raw_imports, list):
        issues.append(Issue("E_SCOPE_DECL_INVALID", "declarations.import_only", 0,
                            "import_only 必须是数组"))
    else:
        for value in raw_imports:
            path = check_path("import_only", value, reasoned=False)
            if path is not None and path.endswith("/"):
                issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0, "import_only 不接受目录条目"))

    for name in ("writes", "created", "generated", "materialized"):
        raw = declarations.get(name, [])
        if not isinstance(raw, list):
            issues.append(Issue("E_SCOPE_DECL_INVALID", f"declarations.{name}", 0,
                                f"{name} 必须是数组"))
            continue
        for value in raw:
            entry = value if isinstance(value, dict) else {"path": value}
            path = check_path(name, entry, reasoned=name == "created")
            if path is None:
                continue
            if name == "writes":
                _check_writes_target(path, label, module_prefixes, owners, issues)
            elif name == "created":
                if path and not path.endswith("/") and "." not in path.split("/")[-1]:
                    issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                                        "目录条目必须以 / 结尾，覆盖其下全部文件"))
                if baseline is not None and (path in baseline or any(
                        matches(entry, path) or path.startswith(entry) for entry in baseline)):
                    issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                                        "created 只对基线（HEAD）里不存在的路径有效；既有文件用 writes"))
                _check_created_global(path, label, block, blocks, owners, issues, baseline,
                                      root=root)
            elif name == "materialized" and not path.startswith(MATERIALIZE_PREFIXES):
                issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                                    "materialized 只许 tests/fixtures/ 与 dispatch/ 下的路径"))
            elif name == "generated" and is_validator_path(path) is not None:
                issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                                    "校验器产物只能由注册动作写，不许声明 generated"))

    for value in _declaration_list(task, "modified"):
        entry = value if isinstance(value, dict) else {}
        path = check_path("modified", entry)
        if path is None:
            continue
        if is_forbidden(path, forbidden):
            issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0, "modified 的目标不得在禁区"))
            continue
        if not any(entry.path == path and entry.owner == label for entry in owners):
            issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                                "modified 只许改 OWNERS 表里属于本任务的路径；机器块围栏不再作为免检凭证"))
        if not _line_ranges(entry) and not entry.get("fields"):
            issues.append(Issue("E_SCOPE_DECL_INVALID", path, 0,
                                "modified 必须写目标行区间（lines）或字段（fields）；机器块围栏不再作为免检凭证"))
    return issues


# ---------------------------------------------------------------- 逐路径判定


def _single_import(text: str) -> bool:
    try:
        body = ast.parse(text.strip()).body
    except (SyntaxError, ValueError):
        return False
    return len(body) == 1 and isinstance(body[0], (ast.Import, ast.ImportFrom))


def _summary(line: str) -> str:
    text = line.replace("\r", " ").replace("\n", " ").replace("\t", " ").strip()
    return text[:60]


def _drift(path: str, line: int, detail: str, changes: Sequence[Any], *,
           code: str = "E_SCOPE_DRIFT") -> Issue:
    if changes:
        added = [change for change in changes if change.kind == "+"]
        excerpt = _summary((added or changes)[0].text)
        if excerpt:
            detail = f"{detail}；该行：{excerpt}"
    return Issue(code, path, line, detail)


def _coverage(task: dict[str, Any], path: str, file: Any) -> Issue | None:
    """``modified`` 的逐行判定：新增与删除都算，纯删除也要落在区间内。"""
    def target(item: Any) -> str | None:
        try:
            return relative_path(item.get("path") if isinstance(item, dict) else item,
                                 allow_dir=True)
        except ValueError:
            return None
    entry = next((item for item in _declaration_list(task, "modified")
                  if target(item) == path), None)
    for change in getattr(file, "changes", ()):
        if entry is None or not _in_ranges(entry, change.line, change.text):
            return Issue("E_SCOPE_DRIFT", path, change.line,
                         f"modified 的目标行区间不含第 {change.line} 行")
    if entry is not None and not getattr(file, "changes", ()):
        return Issue("E_SCOPE_DRIFT", path, 1, "modified 的文件没有任何行区间内变更")
    return None


def _claimed_issue(
    file: Any,
    path: str,
    line: int,
    block: dict[str, Any],
    task: dict[str, Any],
    owners: Sequence["OwnerEntry"],
    repo: "RepoIndex | None",
    changes: Sequence[Any],
    *,
    is_new: bool,
) -> Issue | None:
    """声明与派生属主的有序判定：模块 → 模块测试 → 任务产物 → OWNERS → 兜底。

    ``is_new`` 不是另一条路：新建文件同样走这六条。差别只在最后一格——真正没有
    任何判据指到属主的新路径是“旧图规则①（新路径）”，按 ``repo`` 事实判
    （``repo`` 说没有属主就是 ``E_OWNER_UNKNOWN``）；非新建文件在没有 ``repo``
    时退 ``E_SCOPE_DRIFT``。REQ-113「新建文件不得绕过属主判定」落在这里。
    """
    label = task_label(block, task)
    modified = _declared(task, "modified")
    generated = _declared(task, "generated")
    materialized = _declared(task, "materialized")
    modules = modules_of(block)
    best: tuple[str, int] | None = None
    for module, prefix in modules.items():
        if matches(prefix, path) and (best is None or len(prefix) > best[1]):
            best = (module, len(prefix))
    if best is not None:
        if _mine(block, task, best[0]):
            return None
        return _drift(path, line, "该路径的属主是别的任务（AC-78 按模块声明派生）", changes)
    test_module = _test_owner_name(path, modules)
    if test_module is not None:
        if _mine(block, task, test_module):
            return None
        return _drift(path, line, "该模块测试的属主是别的任务", changes)
    if is_new and any(matches(entry, path) for entry in _declared(task, "created")):
        # ``created`` 是新建路径的显式声明（规则⑥）：命中的是本任务的声明就放行
        # （“该路径属于别人”的情况已由全局属主与 ``_check_created_global`` 判过）。
        return None
    if any(matches(entry, path) for entry in generated):
        return None
    entries = [entry for entry in owners if matches(entry.path, path)]
    if entries:
        if not any(entry.owner == label for entry in entries):
            return _drift(path, line, "该路径在 OWNERS 表里属于别的任务", changes)
        if any(matches(entry, path) for entry in modified):
            return _coverage(task, path, file)
        if any(matches(entry, path) for entry in _declared(task, "writes")):
            return None
        return _drift(path, line, "OWNERS 路径的改动必须用 writes 或 modified 声明", changes)
    if any(matches(entry, path) for entry in materialized):
        return _drift(path, line, "materialized 只与 generated 配对，不能单独放行", changes)
    if any(matches(entry, path) for entry in modified):
        return _coverage(task, path, file)
    if repo is not None and not repo.owns(path):
        return _drift(path, line, "路径不属于任何已声明属主", changes, code="E_OWNER_UNKNOWN")
    return _drift(path, line, "文件未被本任务声明或派生属主认领", changes)


def judge_file(file: Any, path: str, block: dict[str, Any], task: dict[str, Any], *,
               owners: Sequence[OwnerEntry] = (),
               baseline: frozenset[str] | None = None,
               repo: RepoIndex | None = None,
               blocks: Sequence[dict[str, Any]] | None = None,
               root: str | Path = ".") -> Issue | None:
    """单个被改路径的有序判定（forbidden → 删除 → 声明 → 派生属主）。

    ``blocks`` 给定时先按全局属主判：旧图任务改已移交模块必须红（F2）。纯
    ``import_only`` 的单行改动是旧图的迁移通道，仍按局部声明放行。

    ``is_new`` **不再整段放行**（REQ-113 / B2）：新建文件只省掉“基线已有 / prd 下
    新增”这两条不该成立的检查，属主派生照走（见 :func:`_claimed_issue`）。
    """
    changes = getattr(file, "changes", ())
    line = min((change.line for change in changes), default=1)
    patterns = block.get("forbidden")
    forbidden = [item for item in patterns if isinstance(item, str)] if isinstance(patterns, list) else []
    if is_forbidden(path, forbidden):
        return _drift(path, line, "文件命中 forbidden", changes)
    if getattr(file, "is_deleted", False):
        return _drift(path, line, "删除文件不属于声明放行范围", changes)

    is_new = bool(getattr(file, "is_new", False))
    writes = _declared(task, "writes")
    imports = _declared(task, "import_only")

    if any(matches(entry, path) for entry in writes):
        return None
    if is_new:
        if baseline is not None and (path in baseline or any(
                entry.endswith("/") and path.startswith(entry) for entry in baseline)):
            return _drift(path, line, "基线里已存在的路径不能当新增", changes)
        if path == "prd" or path.startswith("prd/"):
            return _drift(path, line, "prd 下新增文件不得放行", changes)
    elif any(matches(entry, path) for entry in imports):
        bad = [change.line for change in changes if not _single_import(change.text)]
        if changes and not bad:
            return None
        return _drift(path, min(bad, default=line),
                      "已声明 import_only 却改了实现行；必须能证明每处变更都是完整单行 import", changes)

    # 新增也过全局属主：落在别人模块前缀里的新文件不许放行（F4 / ruling-r2）。
    global_drift = _global_owner_drift(path, line, block, task, blocks, owners, changes,
                                       root=root)
    if global_drift is not None:
        return global_drift
    return _claimed_issue(
        file, path, line, block, task, owners, repo, changes, is_new=is_new)


# ------------------------------------------------------------ 注册与物化


def check_registration(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = "."
) -> None:
    """注册时的属主派生：模块 / OWNERS 表 / 交叉图冲突；只判不写。

    ``root`` 是注册口传入的项目根；跨图查询一律相对它，不看进程 cwd（F6）。
    """
    tasks = block.get("tasks")
    documents = [task for task in tasks if isinstance(task, dict)] if isinstance(tasks, list) else []
    others = _latest_blocks(root)
    drawing_id = block.get("drawing_id")
    candidate = drawing_id if isinstance(drawing_id, str) else None
    handed = handover_map(
        [*others, block], candidate=candidate, registered=registered_ids(root),
        sources=_settled_sources([*others, block], root),
    )
    for issue in handover_issues(block, [*others, block]):
        findings.append(drawing_finding(issue.code, issue.path, issue.detail))
    for other in others:
        if other.get("drawing_id") == drawing_id:
            continue
        for module in sorted(set(modules_of(block)) & set(modules_of(other))):
            if module not in handed:
                findings.append(drawing_finding(
                    "E_OWNER_DUPLICATE", f"/architecture/modules/{module}",
                    f"模块 {module} 同时被 {other.get('drawing_id')} 与 {drawing_id} 声明，且没有移交条目"))
    if not any(isinstance(task.get("declarations"), dict)
               and "owners" in task["declarations"] for task in documents):
        return
    owners = owner_entries(block)
    for issue in owner_issues(owners):
        findings.append(drawing_finding(issue.code, issue.path, issue.detail))
    known = {task_label(block, task) for task in documents}
    for other in others:
        known.update(task_label(other, task)
                     for task in (other.get("tasks") if isinstance(other.get("tasks"), list) else [])
                     if isinstance(task, dict))
    for entry in owners:
        if entry.owner not in known:
            findings.append(drawing_finding("E_OWNER_UNKNOWN", entry.path,
                                            f"OWNERS 属主 {entry.owner} 不是已注册任务"))
    for module, labels in module_claims(block).items():
        if len(set(labels)) > 1 and module not in handed:
            findings.append(drawing_finding(
                "E_OWNER_DUPLICATE", f"/architecture/modules/{module}",
                f"模块 {module} 被多个任务声明：{' / '.join(labels)}"))


def _commit_owners(entries: tuple[OwnerEntry, ...], check: Iterable[OwnerEntry], known: set[str], root: str | Path) -> Path:
    issues = list(owner_issues(entries))
    issues.extend(Issue("E_OWNER_UNKNOWN", e.path, 0, f"OWNERS 属主 {e.owner} 不是已注册任务") for e in check if e.owner not in known)
    if issues:
        raise RuntimeError(f"OWNERS 表校验失败：{issues[0].code} {issues[0].path}")
    payload = {"schema": OWNERS_SCHEMA, "entries": [{"path": e.path, "owner": e.owner, "reason": e.reason} for e in entries]}
    data = canonical_bytes(payload) + b"\n"
    target = Path(root) / OWNERS_FILE
    if not target.exists() or target.read_bytes() != data:
        drawing_archive.atomic_replace(target, data)
    return target


def rebuild_owners(blocks: Sequence[dict[str, Any]], root: str | Path = ".") -> Path:
    """按可见已核快照事件顺序从零确定性重建 OWNERS.json（不读现有表；只增不减、后版覆盖同 path）。"""
    merged: dict[str, OwnerEntry] = {}
    known: set[str] = set()
    for block in blocks:
        tasks = block.get("tasks")
        known.update(task_label(block, t) for t in (tasks if isinstance(tasks, list) else ()) if isinstance(t, dict))
        block_entries = owner_entries(block)
        if block_issues := owner_issues(block_entries):
            raise RuntimeError(f"OWNERS 表校验失败：{block_issues[0].code} {block_issues[0].path}")
        for entry in block_entries:
            merged[entry.path] = entry
    entries = tuple(sorted(merged.values(), key=lambda item: item.path))
    return _commit_owners(entries, entries, known, root)


def write_owners(block: dict[str, Any], root: str | Path = ".") -> Path | None:
    """物化 ``OWNERS.json``：同内容不重写，变化时先校验再原子替换（DEC-20）。"""
    block_entries = owner_entries(block)
    if not block_entries:
        return None
    if block_issues := owner_issues(block_entries):
        raise RuntimeError(f"OWNERS 表校验失败：{block_issues[0].code} {block_issues[0].path}")
    existing = load_owners(root)
    if existing_issues := owner_issues(existing):
        raise RuntimeError(f"OWNERS 表校验失败：{existing_issues[0].code} {existing_issues[0].path}")
    merged: dict[str, OwnerEntry] = {entry.path: entry for entry in existing}
    for entry in block_entries:
        merged[entry.path] = entry
    entries = tuple(sorted(merged.values(), key=lambda item: item.path))
    tasks = block.get("tasks")
    known = {task_label(block, t) for t in (tasks if isinstance(tasks, list) else ()) if isinstance(t, dict)}
    known.update(entry.owner for entry in existing)
    for other in _latest_blocks(root):
        known.update(task_label(other, t) for t in (other.get("tasks") if isinstance(other.get("tasks"), list) else ()) if isinstance(t, dict))
    return _commit_owners(entries, block_entries, known, root)
