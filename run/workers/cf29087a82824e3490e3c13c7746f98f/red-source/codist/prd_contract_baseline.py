"""PRD 契约债棘轮基线（AGENTS.md R1 / REQ-63 / REQ-88 / AC-141）。

AC-141 的判据接进 ``prd check`` 后，已注册的 PRD rev31 出现 117 条 block
（30 条 manual 缺 ``why``/``judge``/``due`` = 90 条 finding、12 条一条 command
两判据、15 条 command 不能证明只读）。按 R1「冻结现状基线；新增或恶化阻断；
存量按 ratchet 逐步减少；例外必须有 owner 和到期日」，存量债务登记在
``docs/prd-contract-baseline.json``，并且**按 ``(prd.id, prd.revision, prd.hash)``
钉版本**——PRD 一升版，基线就失效，必须重新冻结、重新评估债务。

判定口径（``evaluate`` 是纯函数，``load`` 才读盘）：

- finding 命中基线条目 → 降级为 warn ``E_PRD_CONTRACT_DEBT``，message 带
  ``owner`` / ``due``；
- finding 不在基线 → 保持 block ``E_AC_UNVERIFIABLE``（**新增即阻断**）；
- 基线条目没有对应 finding → block ``E_PRD_BASELINE_STALE``（修好必须删条目，
  留着就是“已修好还挂着债”的假账）；
- 被检查的 PRD 不是基线钉的版本 → block ``E_PRD_BASELINE_PIN``；
- 条目缺 ``owner``/``due``/``reason``、``rule`` 不在闭集、``due`` 不是 ISO 日期
  → block ``E_PRD_BASELINE_SHAPE``；
- ``due`` 早于注入的 ``today`` → block ``E_PRD_BASELINE_OVERDUE``。

``today`` 必须由调用方注入：``prd check`` 传系统日期，测试传固定日期——本模块
不取墙钟。

本模块的 5 个码是**基线专用码**：它们不进 ``codist.codes.CODES``（那份码表与
``docs/PRD.draft.md`` §5.2 逐字同步，而本轮写入范围不含 ``docs/PRD.draft.md``）。
闭集定义在本模块 ``BASELINE_CODES``，severity 与 fix 与主码表同形；把码并进主表
需要先改契约文档，留给督导的下一轮。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping

from .canonical import prd_hash
from .closure_model import (
    RULE_MANUAL_FIELDS,
    RULE_READONLY_COMMAND,
    RULE_TWO_CRITERIA,
)
from .codes import Code

SCHEMA = "codist/prd-contract-baseline@1"
#: 与 :mod:`codist.closure_model` 的 AC-141 规则名共用同一份常量（R4：不复制字面量）。
RULES: frozenset[str] = frozenset(
    {RULE_MANUAL_FIELDS, RULE_TWO_CRITERIA, RULE_READONLY_COMMAND}
)
#: 基线条目按这个顺序落盘与展示（与真实 findings 的三组一一对应）。
RULE_ORDER: tuple[str, ...] = (RULE_MANUAL_FIELDS, RULE_TWO_CRITERIA, RULE_READONLY_COMMAND)
#: 基线文件相对项目根的位置。
RELATIVE_PATH = Path("docs") / "prd-contract-baseline.json"

E_PRD_CONTRACT_DEBT = "E_PRD_CONTRACT_DEBT"
E_PRD_BASELINE_PIN = "E_PRD_BASELINE_PIN"
E_PRD_BASELINE_STALE = "E_PRD_BASELINE_STALE"
E_PRD_BASELINE_SHAPE = "E_PRD_BASELINE_SHAPE"
E_PRD_BASELINE_OVERDUE = "E_PRD_BASELINE_OVERDUE"

#: 基线专用码的闭集（severity + 可执行的 fix）。形状与 ``codist.codes.Code`` 一致。
BASELINE_CODES: dict[str, Code] = {
    E_PRD_CONTRACT_DEBT: Code(
        "把该 AC 的契约修好（补 manual 字段 / 把 command 拆成 cases / 换已登记只读命令），"
        "并在同一次改动里从 docs/prd-contract-baseline.json 删掉这条",
        severity="warn",
    ),
    E_PRD_BASELINE_PIN: Code(
        "按当前 PRD 重新冻结 docs/prd-contract-baseline.json：重估全部条目并更新 prd 钉版本"
    ),
    E_PRD_BASELINE_STALE: Code(
        "从 docs/prd-contract-baseline.json 删掉这条已修好的条目；留着会让基线变成假账"
    ),
    E_PRD_BASELINE_SHAPE: Code(
        "补齐 ac_id/rule/owner/due/reason；rule 只能用闭集，due 用 YYYY-MM-DD"
    ),
    E_PRD_BASELINE_OVERDUE: Code(
        "清掉该契约债，或由 owner 重新登记到期日并说明为什么延期"
    ),
}

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_VERIFY_PATH = re.compile(r"^/acceptance/(\d+)/verify(?:/|$)")


@dataclass(frozen=True)
class BaselineItem:
    """一条已登记的契约债：``(ac_id, rule)`` 是匹配键。"""

    ac_id: str
    rule: str
    owner: str
    due: str
    reason: str
    due_date: date


def finding(code: str, path: str, message: str) -> dict[str, str]:
    """构造一条基线专用 finding；闭集之外直接报错，不允许临时发明码。"""
    try:
        spec = BASELINE_CODES[code]
    except KeyError as exc:  # pragma: no cover - 只在写错码名时触发
        raise KeyError(f"未登记的基线校验码：{code}") from exc
    return {
        "code": code,
        "severity": spec.severity,
        "path": path,
        "message": message,
    }


def load(path: str | Path) -> dict[str, Any] | None:
    """读基线文件；不存在返回 ``None``（没有基线 = 不启用这道棘轮）。

    读盘失败或 JSON 坏掉不抛异常，而是返回带 ``_error`` 的对象，交给
    :func:`evaluate` 报 ``E_PRD_BASELINE_SHAPE``——判不了即拒，不静默跳过。
    """
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as exc:
        return {"_error": f"基线不可读：{exc}"}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {"_error": f"基线不是合法 JSON：{exc}"}
    if not isinstance(data, dict):
        return {"_error": "基线根必须是 JSON 对象"}
    return data


def evaluate(
    findings: Iterable[Mapping[str, Any]],
    block: Mapping[str, Any],
    baseline: Mapping[str, Any] | None,
    *,
    today: date,
) -> list[dict[str, Any]]:
    """按基线重写 findings；纯函数（不读盘、不取墙钟）。

    ``baseline is None`` 时原样返回：没有基线文件的项目不启用棘轮。
    ``today`` 是“今天”，由调用方注入（``prd check`` 传系统日期）。
    """
    result: list[dict[str, Any]] = [dict(item) for item in findings]
    if baseline is None:
        return result

    shape: list[dict[str, str]] = []
    pin = _baseline_pin(baseline, shape)
    items = _baseline_items(baseline, shape)
    if pin is None:
        # 连 pin 都读不出来：不能判任何条目，fail-closed 只报形状。
        return result + shape

    current = (block.get("prd_id"), block.get("revision"), prd_hash(dict(block)))
    if pin != current:
        # 版本不符：基线整体失效，所有 finding 保持 block，不许降级。
        result.extend(shape)
        result.append(finding(
            E_PRD_BASELINE_PIN,
            "/prd",
            "被检查的 PRD 不是基线冻结的版本"
            f"（基线 {pin[0]} rev{pin[1]} {str(pin[2])[:12]}…，"
            f"当前 {current[0]} rev{current[1]} {str(current[2])[:12]}…）；"
            "PRD 升版后必须重新冻结 docs/prd-contract-baseline.json，"
            "不能复用旧 pin 继续降级",
        ))
        return result

    ac_ids = _acceptance_ids(block)
    matched: set[tuple[str, str]] = set()
    rewritten: list[dict[str, Any]] = []
    for item in result:
        key = _debt_key(item, ac_ids)
        registered = items.get(key) if key is not None else None
        if key is None or registered is None:
            rewritten.append(item)
            continue
        matched.add(key)
        rewritten.append(_debt_warning(item, registered))
    result = rewritten

    for key in sorted(items):
        registered = items[key]
        if registered.due_date < today:
            result.append(finding(
                E_PRD_BASELINE_OVERDUE,
                "/items",
                f"{registered.ac_id} {registered.rule} 的契约债已过期"
                f"（owner={registered.owner}，due={registered.due}，"
                f"今天={today.isoformat()}）；到期未清，先修或由 owner 重新登记到期日",
            ))
        if key not in matched:
            result.append(finding(
                E_PRD_BASELINE_STALE,
                "/items",
                f"{registered.ac_id} {registered.rule} 在基线里，但当前 PRD 没有对应 finding："
                "契约已修好，必须从基线删掉这条（留着就是假账）",
            ))
    result.extend(shape)
    return result


def _baseline_pin(
    baseline: Mapping[str, Any], shape: list[dict[str, str]]
) -> tuple[Any, Any, Any] | None:
    """读 ``prd`` 钉版本；形状不对时写 shape finding 并返回 ``None``。"""
    if baseline.get("schema") != SCHEMA:
        shape.append(finding(
            E_PRD_BASELINE_SHAPE, "/schema",
            f"基线 schema 必须是 {SCHEMA}，实际是 {baseline.get('schema')!r}",
        ))
    prd = baseline.get("prd")
    if not isinstance(prd, Mapping):
        shape.append(finding(
            E_PRD_BASELINE_SHAPE, "/prd", "基线缺 prd 钉版本对象（id/revision/hash）"
        ))
        return None
    problems: list[str] = []
    prd_id, revision, content_hash = prd.get("id"), prd.get("revision"), prd.get("hash")
    if not isinstance(prd_id, str) or not prd_id.strip():
        problems.append("prd.id 必须是非空字符串")
    if not isinstance(revision, int) or isinstance(revision, bool):
        problems.append("prd.revision 必须是整数")
    if not isinstance(content_hash, str) or not content_hash.strip():
        problems.append("prd.hash 必须是非空字符串")
    if problems:
        shape.append(finding(
            E_PRD_BASELINE_SHAPE, "/prd",
            "基线钉版本形状不合法：" + "；".join(problems),
        ))
        return None
    return (prd_id.strip(), revision, content_hash.strip())


def _baseline_items(
    baseline: Mapping[str, Any], shape: list[dict[str, str]]
) -> dict[tuple[str, str], BaselineItem]:
    """解析 ``items[]``；坏条目写 shape finding 后跳过，合法条目按 ``(ac_id, rule)`` 索引。"""
    raw_items = baseline.get("items")
    if not isinstance(raw_items, list):
        shape.append(finding(
            E_PRD_BASELINE_SHAPE, "/items", "基线 items 必须是数组"
        ))
        return {}
    items: dict[tuple[str, str], BaselineItem] = {}
    for index, raw in enumerate(raw_items):
        item, problems = _parse_item(raw)
        label = raw.get("ac_id") if isinstance(raw, Mapping) else f"#{index}"
        if problems:
            shape.append(finding(
                E_PRD_BASELINE_SHAPE, f"/items/{index}",
                f"基线条目 {label!r} 形状不合法：{'；'.join(problems)}",
            ))
            continue
        assert item is not None
        key = (item.ac_id, item.rule)
        if key in items:
            shape.append(finding(
                E_PRD_BASELINE_SHAPE, f"/items/{index}",
                f"基线条目 {item.ac_id} {item.rule} 重复：同一 (ac_id, rule) 只能登记一次",
            ))
            continue
        items[key] = item
    return items


def _parse_item(raw: Any) -> tuple[BaselineItem | None, list[str]]:
    if not isinstance(raw, Mapping):
        return None, ["条目必须是 JSON 对象"]
    problems: list[str] = []
    ac_id = raw.get("ac_id")
    if not isinstance(ac_id, str) or not ac_id.strip():
        problems.append("ac_id 必须是非空字符串")
    rule = raw.get("rule")
    if rule not in RULES:
        problems.append(f"rule 必须是 {sorted(RULES)} 之一，实际是 {rule!r}")

    values: dict[str, str] = {}
    for key in ("owner", "due", "reason"):
        value = raw.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{key} 必填且必须是非空字符串")
        else:
            values[key] = value.strip()

    due_date: date | None = None
    due = values.get("due")
    if due is not None:
        if _ISO_DATE.fullmatch(due) is None:
            problems.append("due 必须是 ISO 日期（YYYY-MM-DD）")
        else:
            try:
                due_date = date.fromisoformat(due)
            except ValueError:
                problems.append("due 不是真实存在的日期（YYYY-MM-DD）")
    if problems or due_date is None:
        return None, problems
    assert isinstance(ac_id, str) and isinstance(rule, str)
    return BaselineItem(
        ac_id=ac_id.strip(),
        rule=rule,
        owner=values["owner"],
        due=values["due"],
        reason=values["reason"],
        due_date=due_date,
    ), []


def _acceptance_ids(block: Mapping[str, Any]) -> dict[int, str]:
    """``/acceptance/<index>/verify`` 的 index → AC id；只做定位，不做语义判定。"""
    acceptance = block.get("acceptance")
    if not isinstance(acceptance, list):
        return {}
    result: dict[int, str] = {}
    for index, item in enumerate(acceptance):
        if isinstance(item, Mapping):
            ac_id = item.get("ac_id")
            if isinstance(ac_id, str) and ac_id:
                result[index] = ac_id
    return result


def _debt_key(
    item: Mapping[str, Any], ac_ids: Mapping[int, str]
) -> tuple[str, str] | None:
    """把一条 policy finding 归到 ``(ac_id, rule)``；不是 AC-141 判据就返回 ``None``。"""
    rule = item.get("rule")
    if rule not in RULES:
        return None
    path = item.get("path")
    if not isinstance(path, str):
        return None
    match = _VERIFY_PATH.match(path)
    if match is None:
        return None
    ac_id = ac_ids.get(int(match.group(1)))
    if ac_id is None:
        return None
    return (ac_id, rule)


def _debt_warning(
    item: Mapping[str, Any], registered: BaselineItem
) -> dict[str, Any]:
    """命中基线：原来的 block 换成 warn，message 带 owner / due。"""
    original = item.get("message")
    detail = original if isinstance(original, str) else ""
    return {
        "code": E_PRD_CONTRACT_DEBT,
        "severity": "warn",
        "path": item.get("path") or "/",
        "message": (
            f"{registered.ac_id} {registered.rule} 契约债已登记基线"
            f"（owner={registered.owner}，due={registered.due}）：{detail}"
        ),
    }
