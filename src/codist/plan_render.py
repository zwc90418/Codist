"""把派生事实渲染成 Markdown 进度表。

表格与状态全部来自 ``plan_model`` 的派生结果；只有措辞、里程碑归属、缺口与
未决项来自 ``docs/plan.*.json``。不取墙钟，同一输入逐字节相同。
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .ledger_core import ENVELOPE_KEYS, LedgerError, _validate_milestone_payload, envelope_hash
from .plan_model import compress

HEX64 = re.compile(r"[0-9a-f]{64}")


def render_closed_milestone(
    row: Mapping[str, Any],
    closed_event: Mapping[str, Any] | None = None,
    *,
    chain_valid: bool = True,
) -> str:
    """校验并渲染里程碑状态；仅已验证的 ``milestone.closed`` 可显示「已收口」。"""
    status = str(row.get("status") or "")
    milestone_id = row.get("id")
    if closed_event is None:
        if status == "已收口":
            raise LedgerError(
                f"里程碑 {milestone_id!r} 缺少已验证的 milestone.closed 事件，不得显示已收口",
                code="E_FIELD_OUT_OF_RANGE",
            )
        return status
    if not chain_valid:
        raise LedgerError("无效 milestone.closed：前序事件哈希链校验失败", code="E_FIELD_OUT_OF_RANGE")
    if not isinstance(closed_event, Mapping) or closed_event.get("type") != "milestone.closed":
        raise LedgerError("无效 milestone.closed：事件类型不匹配", code="E_FIELD_OUT_OF_RANGE")
    if set(closed_event) != ENVELOPE_KEYS or closed_event.get("v") != 1:
        raise LedgerError("无效 milestone.closed：事件封套字段或版本不合法", code="E_FIELD_OUT_OF_RANGE")
    event_id, at_val, cause_seq = closed_event.get("event_id"), closed_event.get("at"), closed_event.get("cause_seq")
    if not isinstance(event_id, str) or not event_id.strip() or not isinstance(at_val, str) or not at_val.strip():
        raise LedgerError("无效 milestone.closed：event_id 或 at 非法", code="E_FIELD_OUT_OF_RANGE")
    if cause_seq is not None and (type(cause_seq) is not int or cause_seq < 1):
        raise LedgerError("无效 milestone.closed：cause_seq 必须是正整数或 null", code="E_FIELD_OUT_OF_RANGE")
    actor = closed_event.get("actor")
    if not isinstance(actor, Mapping) or actor.get("role") != "validator":
        raise LedgerError("无效 milestone.closed：发起角色必须为 validator", code="E_FIELD_OUT_OF_RANGE")
    payload = closed_event.get("payload")
    if not isinstance(payload, dict):
        raise LedgerError("无效 milestone.closed：payload 必须是对象", code="E_FIELD_OUT_OF_RANGE")
    try:
        _validate_milestone_payload(payload)
    except LedgerError as exc:
        raise LedgerError(exc.detail, code="E_FIELD_OUT_OF_RANGE") from exc
    if milestone_id is not None and payload["milestone_id"] != milestone_id:
        raise LedgerError(
            f"无效 milestone.closed：事件里程碑 {payload['milestone_id']!r} 与行 {milestone_id!r} 不一致",
            code="E_FIELD_OUT_OF_RANGE",
        )
    obj = closed_event.get("object")
    if not isinstance(obj, Mapping) or obj.get("kind") != "milestone" or obj.get("id") != payload["milestone_id"]:
        raise LedgerError("无效 milestone.closed：object 必须指向同一里程碑", code="E_FIELD_OUT_OF_RANGE")
    seq = closed_event.get("seq")
    if type(seq) is not int or seq < 1:
        raise LedgerError("无效 milestone.closed：seq 必须是正整数", code="E_FIELD_OUT_OF_RANGE")
    prev = closed_event.get("prev_hash")
    if not isinstance(prev, str) or HEX64.fullmatch(prev) is None:
        raise LedgerError("无效 milestone.closed：prev_hash 必须是 64 位十六进制", code="E_FIELD_OUT_OF_RANGE")
    ev_hash = closed_event.get("hash")
    if not isinstance(ev_hash, str) or envelope_hash(dict(closed_event)) != ev_hash:
        raise LedgerError("无效 milestone.closed：事件封套哈希校验失败", code="E_FIELD_OUT_OF_RANGE")
    return "已收口"


def _cell(ids: list[str], *, min_run: int = 4, separator: str = " … ") -> str:
    return compress(ids, min_run=min_run, separator=separator, truncate=True)


def _span(ids: list[str]) -> str:
    if not ids:
        return "—"
    if len(ids) >= 4:
        return f"{ids[0]} … {ids[-1]}"
    return " ".join(ids)


def _drawing_reqs(row: dict[str, Any]) -> list[str]:
    seen: list[str] = []
    for task in row["tasks"]:
        for req in (task.get("traces") or {}).get("req_refs") or []:
            if req not in seen:
                seen.append(req)
    return seen


def _task_phrase(row: dict[str, Any], accepted: set[str]) -> str:
    ids = [task.get("task_id") for task in row["tasks"]]
    done = [task_id for task_id in ids if task_id in accepted]
    if not done:
        return "全部未开工"
    if len(done) == len(ids):
        return "全部已完成"
    return f"{len(done)} 个已完成"


def _headline(state: dict[str, Any]) -> str:
    accepted = state["accepted"]
    active = state["active"]
    requirements = state["requirements"]
    total = len(requirements)
    if active is None:
        return "当前没有已注册的图纸在施工；下一步是先为未覆盖的需求出一张图。"
    covered = [
        row
        for row in requirements
        if row["state"] in {"当前任务", "当前实施图纸", "图纸已注册"}
    ]
    running = [row for row in requirements if row["state"] == "当前任务"]
    task = state["current_task"]
    title = next(
        (row["title"] for row in state["tasks"] if row["id"] == task), "（无待开工任务）"
    )
    phrase = _task_phrase(active, accepted)
    joiner = "" if phrase.startswith("全部") else "，"
    return (
        f"{active['milestone']} 已出图并注册（{active['id']} rev{active['revision']}），"
        f"{len(active['tasks'])} 个任务{joiner}{phrase}，"
        f"当前任务是 **{task}「{title}」**。"
        f"{total} 条需求里 {len(covered)} 条已被 {active['milestone']} 图纸覆盖，"
        f"{len(running)} 条正在实施，其余 {total - len(covered)} 条只有 PRD、还没有图纸。"
    )


def _section_overview(state: dict[str, Any]) -> list[str]:
    total_req = len(state["requirements"])
    total_ac = len(state["prd"].get("acceptance") or [])
    lines = [
        "## 2. 里程碑总览",
        "",
        "| 里程碑 | 交付范围 | 图纸 | 覆盖需求 | 覆盖验收 | 状态 |",
        "|---|---|---|---|---|---|",
    ]
    for bad_event, chain_ok in state.get("invalid_closed") or ():
        render_closed_milestone({}, bad_event, chain_valid=chain_ok)
    closed = state.get("closed_milestones") or {}
    for row in state["milestones"]:
        status = render_closed_milestone(row, closed.get(row["id"]))
        lines.append(
            f"| {row['id']} | {row['scope']} | {row['drawing']} | "
            f"{row['reqs']} / {total_req} | {row['acs']} / {total_ac} | {status} |"
        )
    lines += [
        "",
        "M2–M4 的交付范围取自 `docs/HANDOFF.md` §7；里程碑只定顺序，最终口径仍是 PRD 的 acceptance。",
        "",
    ]
    return lines


def _section_requirements(state: dict[str, Any]) -> list[str]:
    lines = [
        "## 3. 需求全表",
        "",
        "| 需求 | 内容 | 来源 | 里程碑 | 状态 | 交付它的任务 |",
        "|---|---|---|---|---|---|",
    ]
    for row in state["requirements"]:
        lines.append(
            f"| {row['id']} | {row['short']} | {row['origin']} | "
            f"{row['milestone_display']} | {row['state']} | {row['delivery']} |"
        )
    note = state["editorial"].get("milestone_note")
    if note:
        lines += ["", note]
    lines.append("")
    return lines


def _section_drawings(state: dict[str, Any]) -> list[str]:
    lines = [
        "## 4. 图纸",
        "",
        "| 图纸 | 里程碑 | 版本 | 注册状态 | 覆盖需求 | 任务 | 入口 |",
        "|---|---|---|---|---|---|---|",
    ]
    effects = state["editorial"].get("drawing_effects") or {}
    for row in state["drawings"]:
        status = (
            f"已注册（账本 seq {row['seq']}）" if row["registered"] else "未注册"
        )
        lines.append(
            f"| {row['id']} | {row['milestone']} | rev{row['revision']} | {status} | "
            f"{_span(_drawing_reqs(row))} | "
            f"{len(row['tasks'])} 个，{_task_phrase(row, row.get('accepted') or set())} | {row['entry']} |"
        )
    if any(row["id"] in effects for row in state["drawings"]):
        lines += ["", "**做完这张图会得到什么**", ""]
        for row in state["drawings"]:
            effect = effects.get(row["id"])
            if not effect:
                continue
            lines.append(f"- 可用能力：{effect.get('capabilities', '—')}")
            lines.append(f"- 对应需求：{effect.get('requirements', '—')}")
            lines.append(f"- 不包含：{effect.get('excludes', '—')}")
    lines.append("")
    return lines


def _section_tasks(state: dict[str, Any]) -> list[str]:
    lines = [
        "## 5. 任务映射",
        "",
        "| 任务 | 名称 | 依赖 | 覆盖需求 | 覆盖验收 | 交付物 | 验收项 | 状态 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in state["tasks"]:
        deps = (
            compress(row["deps"], min_run=3, separator="–", truncate=False)
            if row["deps"]
            else "无"
        )
        lines.append(
            f"| {row['id']} | {row['title']} | {deps} | {_cell(row['reqs'])} | "
            f"{_cell(row['acs'])} | {row['deliverables']} | {row['expected']} | {row['state']} |"
        )
    lines.append("")
    return lines


def _section_acceptance(state: dict[str, Any]) -> list[str]:
    ac_owner = state["ac_owner"]
    order = [row["id"] for row in state["tasks"]]
    lines = [
        "## 6. 验收覆盖",
        "",
        "| 需求 | 验收项 | 已认领 | 认领任务 | 缺口 |",
        "|---|---|---|---|---|",
    ]
    total_claimed = 0
    total = 0
    for row in state["requirements"]:
        acs = row["acceptance"]
        claimed = [ac for ac in acs if ac in ac_owner]
        gaps = [ac for ac in acs if ac not in ac_owner]
        owners: list[str] = []
        for ac in acs:
            for task_id in ac_owner.get(ac, []):
                if task_id not in owners:
                    owners.append(task_id)
        owners.sort(key=lambda task_id: order.index(task_id) if task_id in order else 99)
        total_claimed += len(claimed)
        total += len(acs)
        lines.append(
            f"| {row['id']} | {_cell(acs)} | {len(claimed)} / {len(acs)} | "
            f"{' '.join(owners) if owners else '—'} | {_cell(gaps) if gaps else '—'} |"
        )
    lines += [
        "",
        f"合计：{total} 条验收，{total_claimed} 条已由任务认领，{total - total_claimed} 条待出图。",
        "",
    ]
    return lines


def _section_gaps(state: dict[str, Any]) -> list[str]:
    gaps = state["gaps"]
    lines = [
        "## 7. 底层支撑与实现缺口",
        "",
        "这些要么是你没明说但必须有（推断项），要么是已确认却还没实现的支撑面。"
        "它们不改变需求清单，但会决定里程碑能否真收口。",
        "",
        "| 项 | 隶属需求 | 现状 | 卡住什么 |",
        "|---|---|---|---|",
    ]
    rows = gaps.get("underlying") or []
    if not rows:
        return lines + ["（暂无）", ""]
    for row in rows:
        lines.append(
            f"| {row['item']} | {_cell(row.get('reqs') or [])} | "
            f"{row['status']} | {row['blocks']} |"
        )
    lines.append("")
    return lines


def _section_undecided(state: dict[str, Any]) -> list[str]:
    lines = [
        "## 8. 未决项",
        "",
        "这些还没定，不要在图纸里假装已定。",
        "",
        "| # | 项 | 来源 | 为什么没定 |",
        "|---|---|---|---|",
    ]
    rows = state["gaps"].get("undecided") or []
    if not rows:
        return lines + ["（暂无）", ""]
    for number, row in enumerate(rows, 1):
        lines.append(
            f"| {number} | {row['item']} | {row['source']} | {row['why']} |"
        )
    lines.append("")
    return lines


RULES = [
    "## 9. 口径与生成规则",
    "",
    "**状态六档**",
    "",
    "| 状态 | 判据 |",
    "|---|---|",
    "| 需求未决 | 只在草稿文档或待办里出现，PRD 没有对应条目 |",
    "| 需求明确 | PRD 有该条目，但所属 revision 未落 `prd.registered` |",
    "| PRD 已注册 | 账本存在覆盖它的 `prd.registered`，且没有图纸认领 |",
    "| 图纸已注册 | 有已注册图纸的 `scope` 覆盖它，且该图纸尚无任务开工 |",
    "| 当前实施图纸 | 覆盖它的图纸正在施工，但不是当前任务所在的那条需求 |",
    "| 当前任务 | 覆盖它的任务就是当前开工任务 |",
    "",
    "**各列来源**",
    "",
    "| 列 | 来源 |",
    "|---|---|",
    "| 需求内容、来源、验收项 | `prd/PRD-0001.md` 机器块的 `requirements` 与 `acceptance` |",
    "| 图纸、里程碑、覆盖范围、任务依赖 | `drawings/*.md` 机器块的 `milestone`、`scope`、`tasks` |",
    "| 任务覆盖需求与验收 | 任务自己的 `traces.req_refs` 与 `traces.ac_refs`（已由校验器强制在 scope 内） |",
    "| 注册状态 | `prd/REGISTRY.json`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` |",
    "| 未出图需求的里程碑 | 编辑判断，权威在同目录 `plan.milestones.json` |",
    "| 底层缺口与未决项 | 编辑判断，权威在同目录 `plan.gaps.json` |",
]


def render(state: dict[str, Any]) -> str:
    lines = [
        "# 施工进度",
        "",
        "> 本文是**生成物，不要手改**。重新生成即可同步。",
        "> 状态口径见 §9；未出图需求的里程碑归属是编辑判断（见 §9 第 3 条），需要操作员确认。",
        "",
        "## 1. 一句话现状",
        "",
        _headline(state),
        "",
    ]
    lines += _section_overview(state)
    lines += _section_requirements(state)
    lines += _section_drawings(state)
    lines += _section_tasks(state)
    lines += _section_acceptance(state)
    lines += _section_gaps(state)
    lines += _section_undecided(state)
    lines += RULES
    return "\n".join(lines) + "\n"
