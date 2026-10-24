"""五段裁决记录的校验、引用与不可变（REQ-61 / AC-79）。

一条裁决记录是 ``declarations.decisions[]`` 里的对象，五段必须齐全：

- ``gap``：未被声明覆盖的缺口是什么；
- ``options``：当时考虑过的选项（不能与 ``decision`` 同文，否则等于没权衡）；
- ``decision``：选定哪条；这一段一经入库不可改写；
- ``owner``：谁对这条裁决负责（``operator`` / ``supervisor``）；
- ``revisit``：什么条件下重访。

``id`` 形如 ``DEC-01``，同一图内不可复用。``status`` 可省略（省略即 ``decided``），
取值只能是 ``proposed`` → ``decided`` → ``done``，只许单向前进。

三个终态码（码表 §8.12，本模块是唯一发出者）：

- ``E_DECISION_INCOMPLETE``：缺段、段为空、id 形状不对、owner/status 不在闭集；
- ``E_DECISION_MISSING``：``decision_refs`` 指不到记录，或 ``proposed`` 的缺口没有
  任何 ``decision_refs`` 指到；
- ``E_DECISION_REOPENED``：同一 id 重复、同一 gap 第二次裁决、改写 ``decision``
  段或状态回退。

``check(block, findings, root=".")`` 在当前机器块内判形状与引用；``root`` 是
``--root`` 指定的项目根（F6 的统一签名），用于读同图上一版产物（F5）：当前版本
尚未登记时，与 ``drawings/<drawing_id>.rev<上一版>.json`` 比对，``decision`` 段被
改写、状态回退或同一 gap 换 id 重开都报 ``E_DECISION_REOPENED``；产物缺失、当前
版本已登记（历史版本不回判）时跳过，不误报。跨版本判定的纯核心是
``check_supersession(previous, current, findings)``。

本模块是 domain 层：除 F5 的只读产物比对（只读、不写盘、不碰账本）外不碰存储。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterator, Sequence

from .drawing_codes import drawing_finding

DECISION_SECTIONS: tuple[str, ...] = ("gap", "options", "decision", "owner", "revisit")
DECISION_OWNERS: frozenset[str] = frozenset({"operator", "supervisor"})
DECISION_STATUSES: tuple[str, ...] = ("proposed", "decided", "done")
DEFAULT_STATUS = "decided"
DEC_ID_PATTERN = re.compile(r"DEC-\d{2}")

_MISSING_HINT = "；缺口必须落成五段记录（gap / options / decision / owner / revisit）"


def status_rank(status: str) -> int:
    """状态在单向链上的位置；不在闭集时抛 ``ValueError``。"""
    try:
        return DECISION_STATUSES.index(status)
    except ValueError as exc:
        raise ValueError(f"未登记的裁决状态：{status}") from exc


def can_transition(previous: str | None, current: str | None) -> bool:
    """状态只能前进（同状态不算变化）：``None`` 表示还没有记录。"""
    if previous is None:
        return True
    old = status_rank(previous)
    new = status_rank(current or DEFAULT_STATUS)
    return new >= old


def _tasks(block: dict[str, Any]) -> Iterator[tuple[int, dict[str, Any]]]:
    tasks = block.get("tasks")
    for position, task in enumerate(tasks if isinstance(tasks, list) else []):
        if isinstance(task, dict):
            yield position, task


def _records(block: dict[str, Any]) -> Iterator[tuple[int, int, dict[str, Any]]]:
    """遍历全部记录：(task 位置, 记录位置, 记录)。``decisions`` 不是数组时跳过。"""
    for position, task in _tasks(block):
        declarations = task.get("declarations")
        values = declarations.get("decisions") if isinstance(declarations, dict) else None
        for offset, record in enumerate(values if isinstance(values, list) else []):
            if isinstance(record, dict):
                yield position, offset, record


def _declarations(task: dict[str, Any]) -> dict[str, Any]:
    value = task.get("declarations")
    return value if isinstance(value, dict) else {}


def _text(record: dict[str, Any], key: str) -> str:
    value = record.get(key)
    return value.strip() if isinstance(value, str) else ""


def _record_id(record: dict[str, Any]) -> str:
    return _text(record, "id")


def _record_status(record: dict[str, Any]) -> str:
    value = record.get("status")
    return value if isinstance(value, str) else DEFAULT_STATUS


def _incomplete(findings: list[dict[str, str]], path: str, message: str) -> None:
    findings.append(drawing_finding("E_DECISION_INCOMPLETE", path, message))


def _missing(findings: list[dict[str, str]], path: str, message: str) -> None:
    findings.append(drawing_finding("E_DECISION_MISSING", path, message + _MISSING_HINT))


def _reopened(findings: list[dict[str, str]], path: str, message: str) -> None:
    findings.append(drawing_finding("E_DECISION_REOPENED", path, message))


def _check_shape(
    record: dict[str, Any], path: str, findings: list[dict[str, str]]
) -> None:
    """逐段判空与形状：五段、id、owner 角色、status 闭集、options 不是 decision 的复写。"""
    for section in DECISION_SECTIONS:
        value = record.get(section)
        if not isinstance(value, str):
            _incomplete(findings, f"{path}/{section}", f"缺 {section} 段；五段不齐不能入库")
        elif not value.strip():
            _incomplete(findings, f"{path}/{section}", f"{section} 段为空；裁决不能留白")
    owner = record.get("owner")
    if isinstance(owner, str) and owner.strip() and owner.strip() not in DECISION_OWNERS:
        _incomplete(
            findings,
            f"{path}/owner",
            f"owner 必须是 {' / '.join(sorted(DECISION_OWNERS))} 之一，实际是 {owner!r}",
        )
    status = record.get("status")
    if status is not None and status not in DECISION_STATUSES:
        _incomplete(
            findings,
            f"{path}/status",
            f"status 必须是 {' → '.join(DECISION_STATUSES)} 之一，实际是 {status!r}",
        )
    if _text(record, "options") and _text(record, "options") == _text(record, "decision"):
        _incomplete(
            findings,
            f"{path}/options",
            "options 与 decision 同文：没有记录权衡过的选项",
        )


def _check_id_and_gap(
    record: dict[str, Any],
    path: str,
    findings: list[dict[str, str]],
    ids: dict[str, str],
    gaps: dict[str, str],
) -> str:
    """id 形状、id 复用、同一 gap 二次裁决；返回可用 id（坏 id 返回空串）。"""
    identity = _record_id(record)
    if not DEC_ID_PATTERN.fullmatch(identity):
        _incomplete(findings, f"{path}/id", "裁决记录必须有 DEC-nn 形状的 id（如 DEC-01）")
        return ""
    if identity in ids:
        _reopened(
            findings,
            f"{path}/id",
            f"记录 id 不可复用：{identity} 已由 {ids[identity]} 使用；"
            "要改旧裁决必须新开 id 并写明推翻条件",
        )
    else:
        ids[identity] = f"{path}/id"
    gap = _text(record, "gap")
    if gap:
        if gap in gaps:
            _reopened(
                findings,
                f"{path}/gap",
                f"同一 gap 已由 {gaps[gap]} 裁决；引用原记录，或新开 id 并写明推翻条件",
            )
        elif identity:
            gaps[gap] = identity
    return identity


def _check_references(
    block: dict[str, Any], ids: dict[str, str], findings: list[dict[str, str]]
) -> set[str]:
    """每个 ``decision_refs`` 必须指到真实记录；返回被引用到的 id 集合。"""
    referenced: set[str] = set()
    for position, task in _tasks(block):
        declarations = _declarations(task)
        refs = declarations.get("decision_refs")
        if refs is None:
            continue
        path = f"/tasks/{position}/declarations/decision_refs"
        if not isinstance(refs, list):
            _incomplete(findings, path, "decision_refs 必须是 DEC-nn 字符串数组")
            continue
        for offset, ref in enumerate(refs):
            target = ref.strip() if isinstance(ref, str) else ""
            if not DEC_ID_PATTERN.fullmatch(target):
                _incomplete(
                    findings,
                    f"{path}/{offset}",
                    f"decision_refs 的每一项必须是 DEC-nn，实际是 {ref!r}",
                )
                continue
            referenced.add(target)
            if target not in ids:
                _missing(
                    findings,
                    f"{path}/{offset}",
                    f"decision_refs 指到 {target}，但本图没有这条记录",
                )
    return referenced


def _check_uncovered(
    block: dict[str, Any],
    referenced: set[str],
    findings: list[dict[str, str]],
) -> None:
    """``proposed`` 是还没裁定的缺口：必须被某个 ``decision_refs`` 指到。"""
    for position, offset, record in _records(block):
        identity = _record_id(record)
        if identity and _record_status(record) == "proposed" and identity not in referenced:
            _missing(
                findings,
                f"/tasks/{position}/declarations/decisions/{offset}/id",
                f"{identity} 还是 proposed：这个未覆盖缺口没有任何 decision_refs 指到",
            )


def _check_declaration_shape(
    block: dict[str, Any], findings: list[dict[str, str]]
) -> None:
    """``decisions`` 必须是对象数组：数组本身或任一元素不是对象都报形状错（F4）。"""
    for position, task in _tasks(block):
        declarations = _declarations(task)
        values = declarations.get("decisions")
        if values is None:
            continue
        base = f"/tasks/{position}/declarations/decisions"
        if not isinstance(values, list):
            _incomplete(
                findings,
                base,
                "decisions 必须是五段记录（gap / options / decision / owner / revisit）数组",
            )
            continue
        for offset, record in enumerate(values):
            if not isinstance(record, dict):
                _incomplete(
                    findings,
                    f"{base}/{offset}",
                    "裁决记录的每一项必须是对象（五段），不能是数字/字符串/null",
                )


def _registered_revisions(root: str | Path, drawing_id: str) -> set[int]:
    """读 ``drawings/REGISTRY.json`` 里某图的已登记版本；缺失或坏文件返回空集。"""
    path = Path(root) / "drawings" / "REGISTRY.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    entries = data.get("entries") if isinstance(data, dict) else None
    revisions: set[int] = set()
    for entry in entries if isinstance(entries, list) else []:
        if (isinstance(entry, dict) and entry.get("drawing_id") == drawing_id
                and isinstance(entry.get("revision"), int)):
            revisions.add(entry["revision"])
    return revisions


def _previous_block(root: str | Path, block: dict[str, Any]) -> dict[str, Any] | None:
    """取同图上一版产物（F5）：当前版本未登记时才有意义；缺失/坏文件一律跳过。"""
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not isinstance(drawing_id, str) or not re.fullmatch(r"DRW-\d{4}", drawing_id):
        return None
    if not isinstance(revision, int) or isinstance(revision, bool) or revision <= 1:
        return None
    if revision in _registered_revisions(root, drawing_id):
        return None  # 已登记版本是历史事实，不回判改写（DEC-03 的既有注册口径）
    directory = Path(root) / "drawings"
    previous_revision: int | None = None
    for candidate in directory.glob(f"{drawing_id}.rev*.json"):
        match = re.fullmatch(re.escape(drawing_id) + r"\.rev(\d+)\.json", candidate.name)
        if match is None:
            continue
        number = int(match.group(1))
        if number < revision and (previous_revision is None or number > previous_revision):
            previous_revision = number
    if previous_revision is None:
        return None
    try:
        data = json.loads(
            (directory / f"{drawing_id}.rev{previous_revision}.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def check(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = "."
) -> None:
    """在当前机器块内判五段形状、id/gap 唯一性与 ``decision_refs`` 的引用关系。

    没有 ``decisions`` 也没有 ``decision_refs`` 的图（例如 ``@1`` 的 DRW-0001）不因
    “没有记录”被拒：只有缺口（引用或 proposed）需要记录。``root`` 用于 F5 的上一版
    产物比对；产物缺失或当前版本已登记时跳过。
    """
    _check_declaration_shape(block, findings)
    ids: dict[str, str] = {}
    gaps: dict[str, str] = {}
    for position, offset, record in _records(block):
        path = f"/tasks/{position}/declarations/decisions/{offset}"
        _check_shape(record, path, findings)
        _check_id_and_gap(record, path, findings, ids, gaps)
    referenced = _check_references(block, ids, findings)
    _check_uncovered(block, referenced, findings)
    previous = _previous_block(root, block)
    if previous is not None:
        check_supersession(previous, block, findings)


def _by_id(block: dict[str, Any]) -> dict[str, tuple[dict[str, Any], str]]:
    result: dict[str, tuple[dict[str, Any], str]] = {}
    for position, offset, record in _records(block):
        identity = _record_id(record)
        if identity and identity not in result:
            result[identity] = (record, f"/tasks/{position}/declarations/decisions/{offset}")
    return result


def check_supersession(
    previous: dict[str, Any],
    current: dict[str, Any],
    findings: list[dict[str, str]],
) -> None:
    """跨版本不可变：``decision`` 段不可改写、状态只前进、同一 gap 不得重开。

    调用方把上一版机器块（已注册的那一版）与当前块传进来。``check`` 只看当前块，
    这一层补的是历史方向；两者都是纯函数。
    """
    old = _by_id(previous)
    new = _by_id(current)
    old_gaps = {
        _text(record, "gap"): identity
        for identity, (record, _) in old.items()
        if _text(record, "gap")
    }
    for identity, (record, path) in new.items():
        if identity in old:
            before = old[identity][0]
            if _text(before, "decision") != _text(record, "decision"):
                _reopened(
                    findings,
                    f"{path}/decision",
                    f"{identity} 的 decision 段不可改写；要推翻它必须新开 id 并写明推翻条件",
                )
            if not can_transition(_record_status(before), _record_status(record)):
                _reopened(
                    findings,
                    f"{path}/status",
                    f"{identity} 的状态只能单向 {' → '.join(DECISION_STATUSES)}，"
                    f"不能从 {_record_status(before)} 退回 {_record_status(record)}",
                )
        elif _text(record, "gap") in old_gaps:
            _reopened(
                findings,
                f"{path}/gap",
                f"同一 gap 已由 {old_gaps[_text(record, 'gap')]} 裁决；"
                "引用原记录，或新开 id 并写明推翻条件",
            )


def records_of(block: dict[str, Any]) -> list[dict[str, Any]]:
    """取机器块里的全部裁决记录（只读视图，供收据与测试计数）。"""
    return [record for _, _, record in _records(block)]


def ids_of(block: dict[str, Any]) -> Sequence[str]:
    """按出现顺序返回记录 id；重复 id 只出现一次。"""
    result: list[str] = []
    for record in records_of(block):
        identity = _record_id(record)
        if identity and identity not in result:
            result.append(identity)
    return tuple(result)
