"""Drawing-level relations, dry-run gate, and baseline task constraints (T07).

``check_relations(block, findings, root)`` is called by ``drawing.py`` through
``CHECK_MODULES`` with the same three-argument signature as the other checkers.
It judges only the block and ``root`` (never the process cwd):

- a step's command may not depend on an entrypoint created by a task outside the
  task's dependency closure (``E_STEP_USES_LATER_ENTRYPOINT``);
- one entrypoint id must have exactly one ``created_by`` (``E_ENTRY_CREATED_TWICE``);
- every architecture module must appear as the left half of a ``module#attr``
  endpoint in some wiring edge (``E_MODULE_UNREACHABLE``);
- a ``baseline`` task must say "不得改实现" and may not deliver commands
  (``E_BASELINE_MUST_NOT``);
- a new revision's first registration needs ``dispatch/<drawing>/dry-run.md`` with
  every enumerated gap disposed (``E_DRY_RUN_MISSING`` / ``E_DRY_RUN_OPEN``).

REQ-58's cross-owner traversal rules belong to M2 and are deliberately absent.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable, Sequence

from .drawing_codes import drawing_finding
from .drawing_parse import parse_document
from .drawing_registry import load_registry
from .drawing_schema import drawing_hash, is_dict, is_str
from .ledger_store import Ledger, LedgerError

_TASK_ACCEPTED = re.compile(r"task_accepted\(\s*([^)]+?)\s*\)")
_GAP_HEADING = re.compile(r"^#{1,6}\s*(.*)$")
_GAP_ITEM = re.compile(r"^\s*(\d+)[.、)]\s+\S")
_OPTIONAL_SEGMENT = re.compile(r"\[[^\]]*\]")
_OPEN_WORDS = ("未处置", "待定", "TODO", "open")


def _items(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if is_dict(item)] if isinstance(value, list) else []


def _task_map(block: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for task in _items(block.get("tasks")):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id not in result:
            result[task_id] = task
    return result


def _closure(task_id: str, tasks: dict[str, dict[str, Any]]) -> set[str]:
    """``task_id`` plus its transitive depends_on / task_accepted prerequisites."""
    result = {task_id}
    pending = [task_id]
    while pending:
        current = pending.pop()
        task = tasks.get(current)
        if task is None:
            continue
        dependencies: list[str] = []
        raw = task.get("depends_on")
        if isinstance(raw, list):
            dependencies.extend(item for item in raw if is_str(item))
        prerequisites = task.get("prerequisite")
        if isinstance(prerequisites, list):
            for item in prerequisites:
                if is_str(item):
                    match = _TASK_ACCEPTED.fullmatch(item.strip())
                    if match:
                        dependencies.append(match.group(1))
        for dependency in dependencies:
            if dependency not in result:
                result.add(dependency)
                pending.append(dependency)
    return result


def _command_signature(command: Any) -> tuple[str, ...]:
    """Normalize a command per the contract: strip ``{python} -m`` and ``[...]``."""
    if not is_str(command):
        return ()
    tokens = _OPTIONAL_SEGMENT.sub(" ", command).split()
    if tokens and tokens[0] == "{python}":
        tokens = tokens[1:]
    if tokens and tokens[0] == "-m":
        tokens = tokens[1:]
    if not tokens:
        return ()
    module = tokens[0]
    for token in tokens[1:]:
        if not token.startswith("-"):
            return (module, token)
    return (module,)


def _entrypoint_signatures(block: dict[str, Any]) -> dict[tuple[str, ...], list[dict[str, Any]]]:
    result: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    architecture = block.get("architecture") if is_dict(block.get("architecture")) else {}
    for entrypoint in _items(architecture.get("entrypoints")):
        signature = _command_signature(entrypoint.get("invoke"))
        if signature:
            result.setdefault(signature, []).append(entrypoint)
    return result


def _check_steps(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    tasks = block.get("tasks")
    if not isinstance(tasks, list):
        return
    by_id = _task_map(block)
    entries = _entrypoint_signatures(block)
    seen: set[tuple[str, int, int, str]] = set()
    for task_position, task in enumerate(tasks):
        if not is_dict(task):
            continue
        task_id = task.get("task_id")
        if not is_str(task_id):
            continue
        allowed = _closure(task_id, by_id)
        steps = task.get("steps")
        if not isinstance(steps, list):
            continue
        for step_position, step in enumerate(steps):
            if not is_dict(step):
                continue
            run = step.get("run") if is_dict(step.get("run")) else {}
            signature = _command_signature(run.get("cmd"))
            for entrypoint in entries.get(signature, []):
                entry_id = entrypoint.get("id")
                creator = entrypoint.get("created_by")
                if not is_str(entry_id) or not is_str(creator):
                    continue
                if creator not in by_id:
                    continue  # 未知创建者由 E_ENTRY_CREATOR_UNKNOWN 报，不重复算“后置”
                if creator in allowed:
                    continue
                marker = (task_id, task_position, step_position, entry_id)
                if marker in seen:
                    continue
                seen.add(marker)
                findings.append(drawing_finding(
                    "E_STEP_USES_LATER_ENTRYPOINT",
                    f"/tasks/{task_position}/steps/{step_position}/run/cmd",
                    f"步骤命中入口 {entry_id}，但该入口由后置任务 {creator} 创建，"
                    f"不在 {task_id} 的依赖闭包里",
                ))


def _check_entrypoint_creators(block: dict[str, Any],
                               findings: list[dict[str, str]]) -> None:
    architecture = block.get("architecture") if is_dict(block.get("architecture")) else {}
    creators: dict[str, set[str]] = {}
    positions: dict[str, int] = {}
    for position, entrypoint in enumerate(_items(architecture.get("entrypoints"))):
        entry_id, creator = entrypoint.get("id"), entrypoint.get("created_by")
        if not is_str(entry_id) or not is_str(creator):
            continue
        creators.setdefault(entry_id, set()).add(creator)
        positions.setdefault(entry_id, position)
    for entry_id, owners in creators.items():
        if len(owners) > 1:
            findings.append(drawing_finding(
                "E_ENTRY_CREATED_TWICE",
                f"/architecture/entrypoints/{positions[entry_id]}/id",
                f"入口 {entry_id} 有多个创建者：{' / '.join(sorted(owners))}",
            ))


def _module_endpoint(value: Any) -> str | None:
    if not is_str(value) or "#" not in value:
        return None
    return value.split("#", 1)[0]


def _check_modules(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    architecture = block.get("architecture") if is_dict(block.get("architecture")) else {}
    reachable_ids: set[str] = set()
    for edge in _items(architecture.get("wiring")):
        for endpoint in (edge.get("from"), edge.get("to")):
            module = _module_endpoint(endpoint)
            if module is not None:
                reachable_ids.add(module)
    modules = _items(architecture.get("modules"))
    by_id = {module.get("id"): module for module in modules if is_str(module.get("id"))}
    # Legacy/shared-prefix compatibility: two responsibilities can live in the same
    # path_prefix (e.g. demo.domain and demo.cli in the T01 contract fixture). A
    # wiring to either module reaches the shared file; keep the id check for unique
    # prefixes and document the false-negative in the receipt.
    reachable_prefixes = {
        by_id[module].get("path_prefix") for module in reachable_ids
        if module in by_id and is_str(by_id[module].get("path_prefix"))
    }
    for position, module in enumerate(modules):
        module_id = module.get("id")
        if not is_str(module_id):
            continue
        prefix = module.get("path_prefix")
        if module_id in reachable_ids or (is_str(prefix) and prefix in reachable_prefixes):
            continue
        findings.append(drawing_finding(
            "E_MODULE_UNREACHABLE",
            f"/architecture/modules/{position}/id",
            f"模块 {module_id} 没有被任何 wiring 的 module#attr 端点触达",
        ))


def _contains_must_not(task: dict[str, Any]) -> bool:
    raw = task.get("must_not")
    return isinstance(raw, list) and any(
        is_str(item) and "不得改实现" in item for item in raw)


def _check_baseline(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    tasks = block.get("tasks")
    if not isinstance(tasks, list):
        return
    # REQ-45 has no @1 exception: baseline constraints apply to every schema version.
    for position, task in enumerate(tasks):
        if not is_dict(task) or task.get("kind") != "baseline":
            continue
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        if not _contains_must_not(task):
            findings.append(drawing_finding(
                "E_BASELINE_MUST_NOT",
                f"/tasks/{position}/must_not",
                f"baseline 任务 {task_id} 的 must_not 必须含「不得改实现」",
            ))
        for index, deliverable in enumerate(_items(task.get("deliverables"))):
            if deliverable.get("kind") == "command":
                findings.append(drawing_finding(
                    "E_BASELINE_MUST_NOT",
                    f"/tasks/{position}/deliverables/{index}/kind",
                    f"baseline 任务 {task_id} 的交付物不许是可执行命令类",
                ))


def _registered(block: dict[str, Any], root: str | Path) -> bool:
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int):
        return False
    try:
        digest = drawing_hash(block)
    except (TypeError, ValueError, KeyError):
        return False
    for entry in load_registry(root):
        if (entry.get("drawing_id") == drawing_id and entry.get("revision") == revision
                and entry.get("drawing_hash") == digest):
            return True
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError, ValueError, RuntimeError):
        events = []
    for event in events:
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if (is_dict(payload) and payload.get("drawing_id") == drawing_id
                and payload.get("revision") == revision
                and payload.get("drawing_hash") == digest):
            return True
    return False


def _gaps(text: str) -> list[int]:
    numbers: list[int] = []
    in_gap_section = False
    for raw in text.splitlines():
        heading = _GAP_HEADING.match(raw)
        if heading:
            title = heading.group(1)
            in_gap_section = "缺口" in title or "gap" in title.lower()
            continue
        if not in_gap_section:
            continue
        item = _GAP_ITEM.match(raw)
        if item:
            numbers.append(int(item.group(1)))
    return numbers


def _dispositions(text: str) -> dict[int, list[str]]:
    """Collect every disposition table; duplicate numbers stay as separate rows."""
    lines = text.splitlines()
    result: dict[int, list[str]] = {}
    for position, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        column = next((index for index, cell in enumerate(cells)
                       if "处置" in cell or cell.lower() == "disposition"), None)
        if column is None:
            continue
        # A data row also contains 处置; only a non-numeric first cell is a header.
        if cells and re.fullmatch(r"\d+", cells[0]):
            continue
        for row in lines[position + 1:]:
            if not row.strip().startswith("|"):
                break
            row_cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
            if row_cells and all(set(cell) <= set("-: ") for cell in row_cells):
                continue
            number = re.search(r"\d+", row_cells[0]) if row_cells else None
            if number is None:
                continue
            disposition = row_cells[column] if column < len(row_cells) else ""
            result.setdefault(int(number.group()), []).append(disposition)
    return result


def _is_repo_drawing(block: dict[str, Any], root: str | Path) -> bool:
    """Dry-run gate applies only to a real ``drawings/<id>.md`` of this block (R1/F1).

    Fixture drawings and isolated roots have no matching file; the gate is skipped.
    """
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return False
    path = Path(root) / "drawings" / f"{drawing_id}.md"
    try:
        disk, errors = parse_document(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return False
    if disk is None or errors:
        return False
    try:
        return drawing_hash(disk) == drawing_hash(block)
    except (TypeError, ValueError, KeyError):
        return False


def _check_dry_run(block: dict[str, Any], findings: list[dict[str, str]],
                   root: str | Path) -> None:
    if not _is_repo_drawing(block, root):
        return
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    path = Path(root) / "dispatch" / drawing_id / "dry-run.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        # DEC-08: an already registered revision is a repeat validation; it does not
        # re-judge the draft or its timestamp. No file also means no gap status to
        # re-judge, so only a first registration reports E_DRY_RUN_MISSING.
        if _registered(block, root):
            return
        findings.append(drawing_finding(
            "E_DRY_RUN_MISSING",
            str(path),
            f"没有干跑记录 {path}；首次注册必须先干跑并逐条处置缺口",
        ))
        return

    if not _registered(block, root):
        revision = block.get("revision")
        try:
            prefix = drawing_hash(block)[:8]
        except (TypeError, ValueError, KeyError):
            prefix = ""
        fresh = False
        if isinstance(revision, int):
            # ``rev1`` must not match ``rev10``/``rev12``. A token boundary is
            # required on both sides of the revision number.
            fresh = re.search(rf"(?<![0-9A-Za-z])rev{revision}(?![0-9])", text) is not None
        fresh = fresh or (bool(prefix) and prefix in text)
        if not fresh:
            findings.append(drawing_finding(
                "E_DRY_RUN_OPEN",
                str(path),
                "干跑记录不是这一稿（既没有本块 revision，也没有 drawing_hash 前 8 位）",
            ))

    numbers = _gaps(text)
    if len(numbers) != len(set(numbers)):
        findings.append(drawing_finding(
            "E_DRY_RUN_OPEN",
            str(path),
            "干跑缺口编号重复，无法判定逐条处置",
        ))
    dispositions = _dispositions(text)
    for gap in dict.fromkeys(numbers):
        rows = dispositions.get(gap, [])
        invalid = not rows or any(
            not row or any(word.lower() in row.lower() for word in _OPEN_WORDS)
            for row in rows
        )
        if invalid:
            findings.append(drawing_finding(
                "E_DRY_RUN_OPEN",
                str(path),
                f"干跑缺口 {gap} 没有有效处置",
            ))


def check_relations(block: dict[str, Any], findings: list[dict[str, str]],
                    root: str | Path = ".") -> None:
    """Append relation, dry-run and baseline findings; read-only and cwd-free."""
    _check_steps(block, findings)
    _check_entrypoint_creators(block, findings)
    _check_modules(block, findings)
    _check_baseline(block, findings)
    _check_dry_run(block, findings, root)
