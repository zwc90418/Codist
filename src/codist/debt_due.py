"""双锚债务到期解析与判定（M7B / REQ-156）。

三张原本绑定 ``arch_rev`` 的 ARCH 侧例外表（``arch/layers-allowlist.json``、
``arch/clock-allowlist.json``、``arch/ratchet.json`` 行内可选 ``due``）统一改用
双锚格式 ``M<N>[A-Z]?@YYYY-MM-DD``（含 ``M7B@2026-12-31`` 等带字母后缀里程碑）：

- 里程碑已收口 **或** 注入日期已过（``today > deadline``），任一成立即逾期；
- 存量整数与历史 ``"M3"`` 基线标记仅作只读兼容；
- 新增条目写整数版本号时显式拒 ``E_DEBT_DUE_BINDS_REV``。

本模块是 ``domain`` 层纯函数：不读盘、不调用系统时钟；已收口里程碑集合与判定日期
由调用方注入。
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any

#: 双锚语法：里程碑 id（如 M7 / M7B / M12） + ``@`` + ISO 日历日期 ``YYYY-MM-DD``。
DUAL_ANCHOR_RE = re.compile(r"^(M\d{1,2}[A-Z]?)@(\d{4}-\d{2}-\d{2})$")
#: 历史 ``"M3"`` 基线标记对应的兼容修订号（仅显式冻结存量身份只读兼容使用）。
M3_LEGACY_REV = 20
#: 冻结的存量整数/历史标记例外身份：(表名, 条目身份键, 原 due 值)。
#: 表名取闭集 ``"layers"`` / ``"clock"`` / ``"ratchet"``；
#: M7B 切双锚时三张 ARCH 侧例外表均无存量整数，故默认冻结集合为空。
LegacyDueIdentity = tuple[str, str, int | str]
FROZEN_LEGACY_DUES: frozenset[LegacyDueIdentity] = frozenset()


def entry_identity(
    table: str, row: Mapping[str, Any], *, path_key: str | None = None
) -> LegacyDueIdentity | None:
    """构造三表与收口共用的显式存量身份键（不以 ARCH 版本号推断存量）。"""
    raw = row.get("due")
    if type(raw) is not int and not isinstance(raw, str):
        return None
    if table == "layers":
        src, dst = row.get("from"), row.get("to")
        if isinstance(src, str) and isinstance(dst, str):
            return ("layers", f"{src}->{dst}", raw)
        return None
    if table == "clock":
        path, line = row.get("path"), row.get("line")
        if isinstance(path, str) and type(line) is int:
            return ("clock", f"{path}:{line}", raw)
        return None
    if table == "ratchet":
        key = path_key if path_key is not None else row.get("path")
        if isinstance(key, str):
            return ("ratchet", key, raw)
        return None
    return None


@dataclass(frozen=True, slots=True)
class DebtDue:
    """解析后的到期锚点：双锚（里程碑 + 硬日期）或存量兼容的整数修订。"""

    raw: str | int
    milestone: str | None = None
    deadline: date | None = None
    legacy_rev: int | None = None

    @property
    def is_legacy(self) -> bool:
        return self.legacy_rev is not None


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def parse_due(
    value: Any,
    *,
    path: str = "/due",
    identity: LegacyDueIdentity | None = None,
    legacy_identities: Collection[LegacyDueIdentity] | None = None,
) -> tuple[DebtDue | None, dict[str, str] | None]:
    """解析到期锚点；非法格式报 ``E_FIELD_OUT_OF_RANGE``，新增整数报 ``E_DEBT_DUE_BINDS_REV``。

    仅当 ``identity`` 显式命中冻结存量集合时才兼容旧整数或 ``"M3"``；不再按 ARCH 版本号猜存量。
    """
    allowed_legacy = FROZEN_LEGACY_DUES if legacy_identities is None else legacy_identities
    if type(value) is int:
        if identity is not None and identity in allowed_legacy:
            return DebtDue(raw=value, legacy_rev=value), None
        return None, _finding(
            "E_DEBT_DUE_BINDS_REV",
            path,
            f"例外 due={value} 绑定了 arch_rev 整数版本号；请改用双锚 M<N>[A-Z]?@YYYY-MM-DD",
        )
    if not isinstance(value, str):
        return None, _finding(
            "E_FIELD_OUT_OF_RANGE",
            path,
            f"到期值必须是双锚字符串 M<N>[A-Z]?@YYYY-MM-DD；实际 {value!r}",
        )
    if value == "M3" and identity is not None and identity in allowed_legacy:
        return DebtDue(raw="M3", legacy_rev=M3_LEGACY_REV), None
    match = DUAL_ANCHOR_RE.fullmatch(value)
    if match is None:
        return None, _finding(
            "E_FIELD_OUT_OF_RANGE",
            path,
            f"到期值必须是双锚 M<N>[A-Z]?@YYYY-MM-DD（如 M8@2026-12-31 或 M7B@2026-12-31）；实际 {value!r}",
        )
    milestone, date_text = match.groups()
    try:
        parsed_date = date.fromisoformat(date_text)
    except ValueError:
        return None, _finding(
            "E_FIELD_OUT_OF_RANGE",
            path,
            f"双锚日期非法（日历上不存在）：{value!r}",
        )
    return DebtDue(raw=value, milestone=milestone, deadline=parsed_date), None


def is_overdue(
    due: DebtDue,
    closed_milestones: Collection[str],
    today: date | None,
    *,
    current_rev: int | None = None,
) -> bool:
    """里程碑已收口 **或** 注入日期已过（``today > deadline``），任一成立即逾期。

    双锚条目完全不依赖 ``current_rev``（升级 ARCH 版本不触发逾期）；存量整数条目
    仍按 ``current_rev > legacy_rev`` 只读兼容。
    """
    if due.legacy_rev is not None:
        return current_rev is not None and current_rev > due.legacy_rev
    if due.milestone is not None and due.milestone in closed_milestones:
        return True
    if due.deadline is not None and today is not None and today > due.deadline:
        return True
    return False


def anchors_milestone(due: DebtDue, milestone: str) -> bool:
    """双锚条目是否锚定在指定里程碑上（收口时不得带着本里程碑未清例外收口）。"""
    return due.milestone is not None and due.milestone == milestone


def overdue_label(
    due: DebtDue,
    closed_milestones: Collection[str],
    today: date | None,
    *,
    closing_milestone: str | None = None,
) -> str:
    """生成可读的逾期/收口阻断说明，保持存量整数文案兼容。"""
    if due.legacy_rev is not None:
        return f"例外已到期（rev{due.legacy_rev}）"
    reasons: list[str] = []
    if closing_milestone is not None and due.milestone == closing_milestone:
        reasons.append(f"锚定在当前收口里程碑 {closing_milestone}")
    elif due.milestone is not None and due.milestone in closed_milestones:
        reasons.append(f"里程碑 {due.milestone} 已收口")
    if due.deadline is not None and today is not None and today > due.deadline:
        reasons.append(f"硬日期 {due.deadline.isoformat()} 已过（当前 {today.isoformat()}）")
    detail = "且".join(reasons) if reasons else "已逾期"
    return f"例外已到期（{due.raw}：{detail}）"


def closed_milestones(events: Iterable[Mapping[str, Any]] | None) -> frozenset[str]:
    """从账本事件中派生已收口里程碑集合（只读 ``milestone.closed``）。"""
    closed: set[str] = set()
    for event in events or ():
        if not isinstance(event, Mapping) or event.get("type") != "milestone.closed":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        milestone_id = payload.get("milestone_id")
        if isinstance(milestone_id, str) and milestone_id.strip():
            closed.add(milestone_id.strip())
    return frozenset(closed)
