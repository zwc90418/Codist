"""任务合同检查：``deliverables`` / ``expected`` / ``must_not``。

这三个字段回答"任务结束后多了什么、哪条命令证明它、哪些语义不许变"。
校验只认边界形状与引用，不规定内部实现：

- 交付物必须有 id / kind / name / shape；
- machine 断言必须绑定本任务真实存在的 run，且该 run 进入 done_when.evidence；
- manual 断言不绑 run，断言文字必须非空；
- must_not 是语义禁区，不能为空；
- ``@3`` 起交付物可选 ``produces`` / ``consumes`` / ``not_consumed``（REQ-71）：
  ``kind`` 走产物闭集，``ref`` 非空，``step`` 必须是本任务真实 run.id，
  ``not_consumed`` 的 owner / reason 都必须非空。``@1/@2`` 不接受这些字段。

实现步骤、文件写集、owner/lease 不在本模块：写集是上一代的失败来源。
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any, Mapping

from . import run_debt
from .declarations import schema_version
from .drawing_artifact import check_artifact_entries
from .drawing_schema import (
    ARTIFACT_DELIVERABLE_KEYS,
    add,
    is_dict,
    is_list,
    is_str,
    items,
    nonempty,
    tasks_of,
)

DELIVERABLE_KINDS = frozenset(
    {"api", "type", "schema", "command", "artifact", "receipt"}
)
EXPECTED_KINDS = frozenset({"machine", "manual"})
DELIVERABLE_ID = r"D-\d{2}"
EXPECTED_ID = r"X-\d{2}"
MAX_NAME = 120
MAX_SHAPE = 300
MAX_ASSERT = 300
MAX_MUST_NOT = 5

#: ``#39``：解释器 token。``{python}`` 是仓库里的可移植写法；其余是历史变体，
#: 一起识别，免得换个写法就绕过判据。
_PYTHON_TOKENS = frozenset(
    {"{python}", "python", "python3", "python.exe", "py", "py.exe"}
)
#: ``#39``：只打用法/版本、不证明断言的参数。
HELP_FLAGS = frozenset({"--help", "-h", "--version"})
_PY_LAUNCHER_VERSION = re.compile(r"-\d+(?:\.\d+)?")


def _today(value: date | str | None) -> date:
    if value is None:
        return date.today()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise TypeError(f"today 必须是 date / YYYY-MM-DD / None：{value!r}")


def machine_cmd_verdict(cmd: Any) -> str | None:
    """判一条 run 命令能不能证明 machine 断言。

    返回 ``None`` 表示允许；否则返回拒绝原因（``help-flag`` / ``bare-module`` /
    ``unparsed``）。判据只看命令本身：

    - ``-m unittest`` / ``-m pytest``：断言在测试里；
    - ``-m codist.<module> <argument>``：断言在检查器输出里，参数只要不是
      ``--help`` / ``-h`` / ``--version`` 即可（``--check``、``check`` 都算）；
    - 裸 ``-m codist.<module>``、任何 help/version 参数、解析不了的 argv 都拒。
    """
    if not isinstance(cmd, str) or not cmd.strip():
        return "unparsed"
    tokens = cmd.split()
    if not tokens or tokens[0] not in _PYTHON_TOKENS:
        return "unparsed"
    tokens = tokens[1:]
    # py launcher：``py -3 -m ...``
    while tokens and _PY_LAUNCHER_VERSION.fullmatch(tokens[0]):
        tokens = tokens[1:]
    if len(tokens) < 2 or tokens[0] != "-m":
        return "unparsed"
    module, rest = tokens[1], tokens[2:]
    # 任何位置出现 help/version 都不算断言（连同 ``-- --help``、``check --help``）。
    # 这一条必须先于 unittest/pytest 放行：``-m unittest --help`` 也是零断言退出 0。
    if any(token in HELP_FLAGS for token in rest):
        return "help-flag"
    if module in {"unittest", "pytest"} or module.startswith(("unittest.", "pytest.")):
        return None
    if not module.startswith("codist."):
        return "unparsed"
    if not rest:
        return "bare-module"
    return None


def check_task_contracts(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    as_if_version: int | None = None,
    root: str | Path | None = None,
    advisories: list[str] | None = None,
    today: date | str | None = None,
) -> None:
    """逐任务检查三个合同字段；结构缺字段由 drawing_schema 先报。

    ``produces`` / ``consumes`` / ``not_consumed`` 是 ``@3`` 的产物闭包字段
    （REQ-71）；``@1/@2`` 出现这些字段由结构层报 ``E_FIELD_UNKNOWN``，不接受。
    ``as_if_version`` 只改版本门（``audit`` 按 ``@4`` 体检老图用），不改块。

    ``root`` 是仓库根：``drawings/RUN-DEBT.json`` 只从它定位，不猜进程 cwd。
    ``advisories`` 收集豁免命中行的文本（由 CLI 打到 stdout，不是 finding）。
    ``today`` 可注入固定日期，测试不依赖真实时钟。
    """
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    debt = run_debt.load(root) if root is not None else run_debt.empty()
    for path, message in debt.malformed:
        add(findings, "E_RUN_DEBT_MALFORMED", path, run_debt.malformed_message(path, message))
    if debt.present:
        for path, message in run_debt.malformed_for_block(debt, block):
            add(
                findings,
                "E_RUN_DEBT_MALFORMED",
                path,
                run_debt.malformed_message(path, message),
            )
        for item in run_debt.expired_for(
            debt, block.get("drawing_id"), block.get("revision"), _today(today)
        ):
            add(
                findings,
                "E_RUN_DEBT_EXPIRED",
                f"drawings/RUN-DEBT.json#/items/{item.index}",
                run_debt.expired_message(item, debt),
            )
    for position, task in enumerate(tasks_of(block)):
        _check_deliverables(task, position, findings, version)
        _check_expected(
            task,
            position,
            findings,
            block=block,
            debt=debt,
            advisories=advisories,
            today=_today(today),
        )
        _check_must_not(task, position, findings)


def _check_deliverables(
    task: dict[str, Any],
    position: int,
    findings: list[dict[str, str]],
    version: int | None = None,
) -> None:
    path = f"/tasks/{position}/deliverables"
    value = task.get("deliverables")
    if not is_list(value) or not value:
        add(findings, "E_FIELD_MISSING", path, "deliverables 至少 1 条：任务交付了什么")
        return
    seen: set[str] = set()
    for offset, item in enumerate(value):
        sub = f"{path}/{offset}"
        if not is_dict(item):
            add(findings, "E_TYPE_MISMATCH", sub, "deliverable 必须是对象")
            continue
        _check_keys(item, ("id", "kind", "name", "shape"), sub, findings)
        allowed = {"id", "kind", "name", "shape", "invariants", "req_refs", "infrastructure"}
        if version is not None and version >= 3:
            # 产物字段是 @3 才登记的契约；@1/@2 出现它们仍按未定义字段拒绝。
            allowed |= set(ARTIFACT_DELIVERABLE_KEYS)
        _check_unknown(item, allowed, sub, findings)
        item_id = item.get("id")
        if is_str(item_id):
            if not re.fullmatch(DELIVERABLE_ID, item_id):
                add(findings, "E_ID_FORMAT", f"{sub}/id", "deliverable id 必须是 D-01 形式")
            if item_id in seen:
                add(findings, "E_ID_DUPLICATE", f"{sub}/id", f"deliverable id 重复：{item_id}")
            seen.add(item_id)
        kind = item.get("kind")
        if is_str(kind) and kind not in DELIVERABLE_KINDS:
            add(
                findings,
                "E_TYPE_MISMATCH",
                f"{sub}/kind",
                "kind 只能是 api / type / schema / command / artifact / receipt",
            )
        for key, label, limit in (
            ("name", "名称", MAX_NAME),
            ("shape", "形状", MAX_SHAPE),
        ):
            if key not in item:
                continue
            if not nonempty(item.get(key)):
                add(findings, "E_FIELD_MISSING", f"{sub}/{key}", f"deliverable {label}不能为空")
            elif len(item[key]) > limit:
                add(
                    findings,
                    "E_FIELD_OUT_OF_RANGE",
                    f"{sub}/{key}",
                    f"deliverable {label}不能超过 {limit} 字",
                )
        _check_invariants(item.get("invariants"), sub, findings)
        _check_req_refs(item.get("req_refs"), sub, findings)
        _check_infrastructure(item.get("infrastructure"), sub, findings)
        if version is not None and version >= 3:
            _check_artifact_fields(item, sub, _run_ids(task), findings)


def _check_artifact_fields(
    deliverable: dict[str, Any],
    path: str,
    run_ids: set[str],
    findings: list[dict[str, str]],
) -> None:
    """REQ-71 的产物字段形状：``produces`` / ``consumes`` / ``not_consumed``。

    只有字段**不存在**才跳过；显式写 ``null`` 与错类型一样按 ``E_TYPE_MISMATCH`` 拒。
    """
    if "produces" in deliverable:
        check_artifact_entries(
            deliverable["produces"], f"{path}/produces", findings,
            allow_step=True, run_ids=run_ids,
        )
    if "consumes" in deliverable:
        check_artifact_entries(
            deliverable["consumes"], f"{path}/consumes", findings,
            allow_step=False,
        )
    if "not_consumed" in deliverable:
        _check_not_consumed(deliverable["not_consumed"], f"{path}/not_consumed", findings)


def _check_not_consumed(
    value: Any, path: str, findings: list[dict[str, str]]
) -> None:
    """``not_consumed`` 只能显式豁免“该交付物的产物没有消费者”。"""
    if not is_dict(value):
        add(findings, "E_TYPE_MISMATCH", path, "not_consumed 必须是对象 {owner, reason}")
        return
    for key in ("owner", "reason"):
        if key not in value:
            add(findings, "E_FIELD_MISSING", f"{path}/{key}", f"not_consumed 缺少 {key}")
        elif not nonempty(value.get(key)):
            add(findings, "E_FIELD_MISSING", f"{path}/{key}", f"not_consumed.{key} 不能为空")
    for key in value:
        if key not in ("owner", "reason"):
            add(findings, "E_FIELD_UNKNOWN", f"{path}/{key}", f"not_consumed 未定义字段 {key}")


def _check_req_refs(value: Any, path: str, findings: list[dict[str, str]]) -> None:
    """REQ-62：交付物用 ``req_refs`` 回指它兑现的需求。"""
    if value is None:
        return
    if not is_list(value) or not value:
        add(findings, "E_TYPE_MISMATCH", f"{path}/req_refs", "req_refs 必须是非空数组")
        return
    for offset, item in enumerate(value):
        if not nonempty(item):
            add(findings, "E_TYPE_MISMATCH", f"{path}/req_refs/{offset}",
                "req_refs 的每一项必须是非空字符串（REQ-xx）")


def _check_infrastructure(value: Any, path: str, findings: list[dict[str, str]]) -> None:
    """REQ-62 的例外：没有需求回指时，必须显式登记 owner 与理由。"""
    if value is None:
        return
    if not is_dict(value):
        add(findings, "E_TYPE_MISMATCH", f"{path}/infrastructure",
            "infrastructure 必须是对象 {owner, reason}")
        return
    for key in ("owner", "reason"):
        if key not in value:
            add(findings, "E_FIELD_MISSING", f"{path}/infrastructure/{key}",
                f"infrastructure 缺少 {key}")
        elif not nonempty(value.get(key)):
            add(findings, "E_FIELD_MISSING", f"{path}/infrastructure/{key}",
                f"infrastructure.{key} 不能为空")
    for key in value:
        if key not in ("owner", "reason"):
            add(findings, "E_FIELD_UNKNOWN", f"{path}/infrastructure/{key}",
                f"infrastructure 未定义字段 {key}")


def _check_invariants(
    value: Any, path: str, findings: list[dict[str, str]]
) -> None:
    if value is None:
        return
    if not is_list(value) or not value:
        add(findings, "E_TYPE_MISMATCH", f"{path}/invariants", "invariants 必须是非空数组")
        return
    if len(value) > 5:
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            f"{path}/invariants",
            "invariants 最多 5 条",
        )
    for offset, item in enumerate(value):
        if not nonempty(item):
            add(
                findings,
                "E_FIELD_MISSING",
                f"{path}/invariants/{offset}",
                "invariant 必须是非空字符串",
            )


def _check_expected(
    task: dict[str, Any],
    position: int,
    findings: list[dict[str, str]],
    *,
    block: Mapping[str, Any] | None = None,
    debt: run_debt.RunDebt | None = None,
    advisories: list[str] | None = None,
    today: date | None = None,
) -> None:
    path = f"/tasks/{position}/expected"
    value = task.get("expected")
    if not is_list(value) or not value:
        add(findings, "E_FIELD_MISSING", path, "expected 至少 1 条：哪条命令/评审证明它")
        return
    run_ids = _run_ids(task)
    evidence = _evidence_ids(task)
    steps = _run_index(task)
    seen: set[str] = set()
    for offset, item in enumerate(value):
        sub = f"{path}/{offset}"
        if not is_dict(item):
            add(findings, "E_TYPE_MISMATCH", sub, "expected 必须是对象")
            continue
        _check_keys(item, ("id", "kind", "assert"), sub, findings)
        _check_unknown(item, {"id", "kind", "run", "assert"}, sub, findings)
        item_id = item.get("id")
        if is_str(item_id):
            if not re.fullmatch(EXPECTED_ID, item_id):
                add(findings, "E_ID_FORMAT", f"{sub}/id", "expected id 必须是 X-01 形式")
            if item_id in seen:
                add(findings, "E_ID_DUPLICATE", f"{sub}/id", f"expected id 重复：{item_id}")
            seen.add(item_id)
        kind = item.get("kind")
        if is_str(kind) and kind not in EXPECTED_KINDS:
            add(findings, "E_TYPE_MISMATCH", f"{sub}/kind", "kind 只能是 machine / manual")
        if "assert" in item:
            if not nonempty(item.get("assert")):
                add(findings, "E_FIELD_MISSING", f"{sub}/assert", "assert 必须写清证明什么")
            elif len(item["assert"]) > MAX_ASSERT:
                add(
                    findings,
                    "E_FIELD_OUT_OF_RANGE",
                    f"{sub}/assert",
                    f"assert 不能超过 {MAX_ASSERT} 字",
                )
        if kind == "machine":
            _check_machine_run(item, sub, run_ids, evidence, findings)
            _check_machine_assertion(
                task,
                block or {},
                position,
                offset,
                item,
                steps,
                findings,
                debt=debt if debt is not None else run_debt.empty(),
                advisories=advisories,
                today=today if today is not None else date.today(),
            )
        elif kind == "manual" and "run" in item:
            add(
                findings,
                "E_TYPE_MISMATCH",
                f"{sub}/run",
                "manual 断言不绑 run；由评审检查点证明",
            )


def _check_machine_assertion(
    task: dict[str, Any],
    block: Mapping[str, Any],
    position: int,
    offset: int,
    item: dict[str, Any],
    steps: dict[str, tuple[int, Mapping[str, Any]]],
    findings: list[dict[str, str]],
    *,
    debt: run_debt.RunDebt,
    advisories: list[str] | None,
    today: date,
) -> None:
    """``#39``：green 的 machine 断言不能只绑 ``--help`` / 裸模块。

    只判 ``expect_exit == 0``：red 负例靠退出码与 assert 文本证明拒绝行为，
    本来就不该跑检查器。命中断言判据的 run 才查 RUN-DEBT；豁免逐字段全等且
    未过期时只打 advisory，不改退出码。
    """
    run_id = item.get("run")
    entry = steps.get(run_id) if isinstance(run_id, str) else None
    if entry is None:  # 结构错已由 E_EVIDENCE_UNKNOWN 报过
        return
    step_index, run = entry
    if run.get("expect_exit") != 0:
        return
    cmd = run.get("cmd")
    verdict = machine_cmd_verdict(cmd)
    if verdict is None:
        return
    drawing, rev = block.get("drawing_id"), block.get("revision")
    exempt = None
    if isinstance(drawing, str) and isinstance(rev, int) and not isinstance(rev, bool):
        exempt = run_debt.exemption(
            debt, drawing, rev, task.get("task_id"), run_id, cmd
        )
    if exempt is not None and not run_debt.is_expired(debt, today):
        if advisories is not None:
            line = run_debt.advisory(debt, exempt)
            if line not in advisories:
                advisories.append(line)
        return
    add(
        findings,
        "E_MACHINE_RUN_NOT_ASSERTING",
        f"/tasks/{position}/steps/{step_index}/run/cmd",
        (
            f"green machine 断言 {item.get('id')} 绑定的 run {run_id} 只证明 "
            f"{verdict}，没有检查器断言：{cmd}"
        ),
    )


def _check_machine_run(
    item: dict[str, Any],
    path: str,
    run_ids: set[str],
    evidence: set[str] | None,
    findings: list[dict[str, str]],
) -> None:
    run = item.get("run")
    if not nonempty(run):
        add(findings, "E_FIELD_MISSING", f"{path}/run", "machine 断言必须绑定 steps[].run.id")
        return
    if run not in run_ids:
        add(
            findings,
            "E_EVIDENCE_UNKNOWN",
            f"{path}/run",
            f"machine 断言引用了本任务不存在的 run：{run}",
        )
        return
    if evidence is not None and run not in evidence:
        add(
            findings,
            "E_EVIDENCE_UNKNOWN",
            f"{path}/run",
            f"machine 断言的 run {run} 不在 done_when.evidence 中，不算收口证据",
        )


def _check_must_not(
    task: dict[str, Any], position: int, findings: list[dict[str, str]]
) -> None:
    path = f"/tasks/{position}/must_not"
    value = task.get("must_not")
    if not is_list(value) or not value:
        add(findings, "E_FIELD_MISSING", path, "must_not 至少 1 条语义禁区")
        return
    if len(value) > MAX_MUST_NOT:
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            path,
            f"must_not 最多 {MAX_MUST_NOT} 条；多了说明任务该拆",
        )
    for offset, item in enumerate(value):
        if not nonempty(item):
            add(
                findings,
                "E_FIELD_MISSING",
                f"{path}/{offset}",
                "must_not 必须是非空字符串",
            )


def _run_ids(task: dict[str, Any]) -> set[str]:
    result: set[str] = set()
    for step in items(task.get("steps")):
        run = step.get("run")
        if is_dict(run) and nonempty(run.get("id")):
            result.add(run["id"])
    return result


def _run_index(task: dict[str, Any]) -> dict[str, tuple[int, Mapping[str, Any]]]:
    """``run_id -> (step 下标, run 对象)``；finding 的 path 要指到真实步骤。"""
    result: dict[str, tuple[int, Mapping[str, Any]]] = {}
    for index, step in enumerate(items(task.get("steps"))):
        if not is_dict(step):
            continue
        run = step.get("run")
        if is_dict(run) and nonempty(run.get("id")):
            result.setdefault(run["id"], (index, run))
    return result


def _evidence_ids(task: dict[str, Any]) -> set[str] | None:
    done = task.get("done_when")
    if not is_dict(done):
        return None
    evidence = done.get("evidence")
    if not is_list(evidence):
        return None
    return {item for item in evidence if is_str(item)}


def _check_keys(
    item: dict[str, Any],
    keys: tuple[str, ...],
    path: str,
    findings: list[dict[str, str]],
) -> None:
    for key in keys:
        if key not in item:
            add(findings, "E_FIELD_MISSING", f"{path}/{key}", f"缺少字段 {key}")


def _check_unknown(
    item: dict[str, Any],
    allowed: set[str],
    path: str,
    findings: list[dict[str, str]],
) -> None:
    for key in item:
        if key not in allowed:
            add(findings, "E_FIELD_UNKNOWN", f"{path}/{key}", f"未定义字段 {key}")
