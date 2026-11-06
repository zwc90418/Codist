"""``drawings/RUN-DEBT.json``：``#39`` 运行断言的存量枚举豁免。

判据（§2.1）是通用规则：``expected[].kind == "machine"`` 且绑定的
``steps[].run.expect_exit == 0`` 时，run 必须证明断言——跑测试
（``-m unittest`` / ``-m pytest``）或跑检查器的子命令。``--help`` /
``-h`` / ``--version``、裸模块、解析不了的 argv 都不算证明。

存量图里恰好有三条旧命令命中了这条规则。本轮**不改图纸**，用一份显式枚举的
债务文件登记它们；豁免只在 ``(drawing, rev, task, run, cmd)`` 逐字段全等时
生效，且过了 ``due`` 就改报 ``E_RUN_DEBT_EXPIRED``。这里没有任何通配符：
写错一个字段就不匹配，图升版也不匹配。

文件自身 fail-closed：schema 不对、字段缺失、重复键、``rev`` 非正整数、
``due`` 不是 ``YYYY-MM-DD``、``cmd`` 与图内实际 run 不一致，一律
``E_RUN_DEBT_MALFORMED``；坏条目不会因为“读不出来”而被当成放行。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Mapping

SCHEMA = "codist/run-debt@1"
RELATIVE = Path("drawings") / "RUN-DEBT.json"
DUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TOP_LEVEL_KEYS = ("schema", "owner", "due", "items")
ITEM_KEYS = (
    "drawing",
    "rev",
    "task",
    "run",
    "expected",
    "cmd",
    "reason",
    "target_milestone",
)
#: 豁免身份：五个字段必须逐字段全等。
IDENTITY_KEYS = ("drawing", "rev", "task", "run", "cmd")


class _DuplicateMembers(ValueError):
    """JSON 对象里出现重复成员；``json.loads`` 默认会静默保留最后一个。"""

    def __init__(self, key: str) -> None:
        super().__init__(key)
        self.key = key


def _no_duplicate_members(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    seen: set[str] = set()
    for key, value in pairs:
        if key in seen:
            raise _DuplicateMembers(key)
        seen.add(key)
        result[key] = value
    return result


@dataclass(frozen=True)
class DebtItem:
    index: int
    drawing: str
    rev: int
    task: str
    run: str
    expected: str
    cmd: str
    reason: str
    target_milestone: str


@dataclass(frozen=True)
class RunDebt:
    path: Path
    present: bool = False
    owner: str = ""
    due: date | None = None
    items: tuple[DebtItem, ...] = ()
    #: ``(path, message)``；path 已经带 ``drawings/RUN-DEBT.json#`` 前缀。
    malformed: tuple[tuple[str, str], ...] = ()

    def usable(self) -> bool:
        """文件存在、结构可读且 ``due`` 合法，才允许它抑制 finding。"""
        return self.present and self.due is not None


def _where(index: int | None = None, field: str | None = None) -> str:
    path = "drawings/RUN-DEBT.json"
    if index is not None:
        path += f"#/items/{index}"
    elif field is not None:
        path += f"#/{field}"
    if index is not None and field is not None:
        path += f"/{field}"
    return path


def empty(root: str | Path = ".") -> RunDebt:
    return RunDebt(path=Path(root) / RELATIVE)


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_rev(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _parse_due(value: Any) -> date | None:
    if not isinstance(value, str) or not DUE_RE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def load(root: str | Path = ".") -> RunDebt:
    """读并校验债务文件；文件不存在 = 没有债务，不是错误。"""
    path = Path(root) / RELATIVE
    if not path.is_file():
        return RunDebt(path=path)
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_duplicate_members,
        )
    except _DuplicateMembers as exc:
        return RunDebt(path=path, present=True, malformed=(
            (_where(), f"JSON 对象出现重复字段 {exc.key!r}（后值不能覆盖前值）"),
        ))
    except UnicodeDecodeError:
        return RunDebt(path=path, present=True, malformed=(
            (_where(), "文件不是合法 UTF-8"),
        ))
    except json.JSONDecodeError as exc:
        return RunDebt(path=path, present=True, malformed=(
            (_where(), f"不是合法 JSON：{exc.msg}（第 {exc.lineno} 行）"),
        ))
    except OSError as exc:
        return RunDebt(path=path, present=True, malformed=(
            (_where(), f"读不出来：{exc}"),
        ))
    if not isinstance(data, dict):
        return RunDebt(path=path, present=True, malformed=(
            (_where(), "顶层必须是对象"),
        ))

    malformed: list[tuple[str, str]] = []
    for key in data:
        if key not in TOP_LEVEL_KEYS:
            malformed.append((_where(field=key), f"未定义字段 {key}"))
    owner = data.get("owner")
    if not _is_text(owner):
        malformed.append((_where(field="owner"), "owner 必须是非空字符串"))
    due_raw = data.get("due")
    due = _parse_due(due_raw)
    if due is None:
        malformed.append((_where(field="due"), f"due 必须是 YYYY-MM-DD：{due_raw!r}"))
    if data.get("schema") != SCHEMA:
        malformed.append((_where(field="schema"), f'schema 必须是 "{SCHEMA}"'))

    raw_items = data.get("items")
    if not isinstance(raw_items, list):
        malformed.append((_where(field="items"), "items 必须是数组"))
        raw_items = []

    items: list[DebtItem] = []
    seen: set[tuple[str, int, str, str, str]] = set()
    for index, raw in enumerate(raw_items):
        if not isinstance(raw, dict):
            malformed.append((_where(index), "条目必须是对象"))
            continue
        bad = False
        for key in ITEM_KEYS:
            if key not in raw:
                malformed.append((_where(index, key), f"缺少字段 {key}"))
                bad = True
        for key in raw:
            if key not in ITEM_KEYS:
                malformed.append((_where(index, key), f"未定义字段 {key}"))
                bad = True
        for key in ITEM_KEYS:
            if key not in raw:
                continue
            if key == "rev":
                if not _is_rev(raw[key]):
                    malformed.append((_where(index, key), f"rev 必须是正整数：{raw[key]!r}"))
                    bad = True
            elif not _is_text(raw[key]):
                malformed.append((_where(index, key), f"{key} 必须是非空字符串"))
                bad = True
        if bad:
            continue
        item = DebtItem(
            index=index,
            drawing=raw["drawing"],
            rev=raw["rev"],
            task=raw["task"],
            run=raw["run"],
            expected=raw["expected"],
            cmd=raw["cmd"],
            reason=raw["reason"],
            target_milestone=raw["target_milestone"],
        )
        identity = tuple(getattr(item, key) for key in IDENTITY_KEYS)
        if identity in seen:
            malformed.append((
                _where(index),
                "重复键：同一 (drawing, rev, task, run, cmd) 出现多次",
            ))
            continue
        seen.add(identity)
        items.append(item)

    return RunDebt(
        path=path,
        present=True,
        owner=owner if _is_text(owner) else "",
        due=due,
        items=tuple(items),
        malformed=tuple(malformed),
    )


def identity(item: DebtItem) -> tuple[Any, ...]:
    return tuple(getattr(item, key) for key in IDENTITY_KEYS)


def exemption(
    debt: RunDebt,
    drawing: str,
    rev: int,
    task: str,
    run: str,
    cmd: str,
) -> DebtItem | None:
    """按 ``(drawing, rev, task, run, cmd)`` 逐字段全等查豁免；``rev`` 漂移不匹配。"""
    if not debt.usable():
        return None
    wanted = (drawing, rev, task, run, cmd)
    for item in debt.items:
        if identity(item) == wanted:
            return item
    return None


def is_expired(debt: RunDebt, today: date) -> bool:
    """``today > due`` 才算过期；到期当天仍可用。"""
    return debt.due is not None and today > debt.due


def expired_for(
    debt: RunDebt, drawing: Any, rev: Any, today: date
) -> list[DebtItem]:
    if not debt.usable() or not _is_text(drawing) or not _is_rev(rev):
        return []
    return [
        item
        for item in debt.items
        if item.drawing == drawing and item.rev == rev and is_expired(debt, today)
    ]


def _block_runs(block: Mapping[str, Any]) -> dict[str, dict[str, Mapping[str, Any]]]:
    """``task_id -> {run_id: run}``；只看结构合法的步骤。"""
    result: dict[str, dict[str, Mapping[str, Any]]] = {}
    tasks = block.get("tasks")
    if not isinstance(tasks, list):
        return result
    for task in tasks:
        if not isinstance(task, Mapping):
            continue
        task_id = task.get("task_id")
        if not _is_text(task_id):
            continue
        runs: dict[str, Mapping[str, Any]] = {}
        steps = task.get("steps")
        if isinstance(steps, list):
            for step in steps:
                if not isinstance(step, Mapping):
                    continue
                run = step.get("run")
                if isinstance(run, Mapping) and _is_text(run.get("id")):
                    runs[run["id"]] = run
        result[task_id] = runs
    return result


def malformed_for_block(
    debt: RunDebt, block: Mapping[str, Any]
) -> list[tuple[str, str]]:
    """核对本图本版债务条目的 ``task/run/cmd`` 是否与图内实际 run 一致。

    只核对 ``drawing + rev`` 都命中的条目：rev 漂移（图升版）不是“文件坏了”，
    而是豁免失效——那条债务不再匹配，实际 run 按通用判据重新判。
    """
    if not debt.present:
        return []
    drawing = block.get("drawing_id")
    revision = block.get("revision")
    if not _is_text(drawing) or not _is_rev(revision):
        return []
    runs = _block_runs(block)
    findings: list[tuple[str, str]] = []
    for item in debt.items:
        if item.drawing != drawing or item.rev != revision:
            continue
        task_runs = runs.get(item.task)
        if task_runs is None:
            findings.append(
                (_where(item.index, "task"), f"图内没有任务 {item.task}")
            )
            continue
        run = task_runs.get(item.run)
        if run is None:
            findings.append(
                (_where(item.index, "run"), f"任务 {item.task} 内没有 run {item.run}")
            )
            continue
        if run.get("cmd") != item.cmd:
            findings.append((
                _where(item.index, "cmd"),
                f"cmd 与图内实际 run {item.run} 不一致：登记 {item.cmd!r}，实际 {run.get('cmd')!r}",
            ))
    return findings


def advisory(debt: RunDebt, item: DebtItem) -> str:
    due = debt.due.isoformat() if debt.due is not None else "?(due 不可读)"
    return (
        f"advisory: RUN-DEBT {item.drawing} rev{item.rev} "
        f"{item.task}/{item.run}: {item.reason} "
        f"(owner={debt.owner or '?'}, due={due}, target={item.target_milestone})"
    )


def expired_message(item: DebtItem, debt: RunDebt) -> str:
    due = debt.due.isoformat() if debt.due is not None else "?"
    return (
        f"RUN-DEBT 已过期（due={due}）：{item.drawing} rev{item.rev} "
        f"{item.task}/{item.run} 仍在跑不证明断言的命令：{item.cmd}"
    )


def malformed_message(path: str, message: str) -> str:
    return f"{path}：{message}"
