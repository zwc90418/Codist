"""评审债务：历史清单 `reviews/REVIEW-DEBT.json` 与 P0–P3 收口债 `reviews/P2-DEBT.json`。

两部分共用同一个模块，因为它们是同一件事的两种归宿：

1. **历史评审债务**（REQ-100 / AC-123）：``reviews/REVIEW-DEBT.json``，记录
   “没评审过的已注册制品”，形状与覆盖判据见 :func:`validate`。
2. **P0–P3 收口债**（REQ-15 / REQ-18 / REQ-57）：``reviews/P2-DEBT.json``，记录
   评审结论里的 P0/P1/P2/P3 findings。P2 是收口债务清单：不阻塞继续派工、收口
   必须清零，**没有** p2→p3 自动降级路径；P3 不阻塞，但要挂账必须转成带 owner
   与到期条件的欠账记录。收口门 :func:`closure_gate` 只读这份清单。

P0–P3 的**唯一**口径是 :data:`SEVERITY_POLICY` / :data:`ESCALATION_RULES`；
:data:`PROMPT_PATH` 指向的提示词是可读投影，:func:`prompt_problems` 逐字核对
“四档 + 跨门槛取高”是否仍然同源（AC-22）。

历史评审债务（原有语义，本节以下不变）
--------------------------------------

M1–M3 注册的 12 张图纸与 ARCH 从未过评审（只有 ``PRD-0001`` rev17 有一次人工评审记录）。
这份清单把那些「欠着的评审」登记成**可枚举**条目：每条给 owner 与到期，由 M5 补审；
清单本身要能被机器读出条数，**不许靠"没人记得"清账**。

形状（``codist/review-debt@1``）::

    {"schema": "codist/review-debt@1",
     "owner": "supervisor", "updated_at": "<ISO-8601 带时区>", "note": "…",
     "items": [{"artifact": {"kind","id","rev","hash"},
                "status": "placeholder"|"unreviewed"|"reviewed",
                "owner": "supervisor", "due": "2026-12-31",
                "target_milestone": "M5", "reason": "…"}]}

三条机器判据：

1. 形状合法（:data:`ITEM_KEYS` 全在、``due`` 是可解析日期、``status`` 在闭集里）；
2. 条目指向**真实存在**的已注册制品（drawing / prd / arch / milestones）；
3. 覆盖：每张已注册图纸都要有一条、且至少各有一条 PRD 与 ARCH 条目
   （``E_REVIEW_DEBT_COVERAGE``）——否则就是"悄悄把债务删了"。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

from .arch_schema import parse as parse_arch
from .canonical import canonical_bytes, sha256_hex
from .drawing_parse import parse_document as parse_drawing

SCHEMA = "codist/review-debt@1"
PATH = Path("reviews") / "REVIEW-DEBT.json"
KINDS = ("prd", "arch", "milestones", "drawing")
STATUSES = frozenset({"placeholder", "unreviewed", "reviewed"})
ITEM_KEYS = frozenset(
    {"artifact", "status", "owner", "due", "target_milestone", "reason"}
)
ARTIFACT_KEYS = frozenset({"kind", "id", "rev", "hash"})

# --------------------------------------------------------------------------- #
# P0–P3 口径（REQ-15 / AC-22）与 p2 收口债（REQ-18 / REQ-57 / AC-26 / AC-73）
# --------------------------------------------------------------------------- #

#: P0–P3 四档闭集；severity 越界一律拒绝（W-01 的 ``E_FIELD_OUT_OF_RANGE``）。
SEVERITIES = ("p0", "p1", "p2", "p3")
SEVERITY_SET = frozenset(SEVERITIES)
#: P0/P1 阻塞继续派工；P2 不阻塞派工但记收口债；P3 不阻塞。
BLOCKING_SEVERITIES = frozenset({"p0", "p1"})
CLOSURE_DEBT_SEVERITIES = frozenset({"p2"})
NON_BLOCKING_SEVERITIES = frozenset({"p3"})
#: 四档口径与提示词要逐字出现的标记；提示词是可读投影，不是第二套判据。
SEVERITY_POLICY: dict[str, dict[str, Any]] = {
    "p0": {
        "label": "P0", "blocking": True, "markers": ("阻塞继续派工",),
        "statement": "P0：阻塞继续派工；不修完不得进入下一步",
    },
    "p1": {
        "label": "P1", "blocking": True, "markers": ("阻塞继续派工",),
        "statement": "P1：阻塞继续派工；不修完不得进入下一步",
    },
    "p2": {
        "label": "P2", "blocking": False, "markers": ("记收口债", "收口必须清零"),
        "statement": "P2：不阻塞继续派工，记收口债；收口必须清零",
    },
    "p3": {
        "label": "P3", "blocking": False, "markers": ("不阻塞",),
        "statement": (
            "P3：不阻塞任何门；改了更好，不改也对；要挂账必须转成有 owner "
            "与到期条件的欠账记录，否则收口拒绝"
        ),
    },
}
#: 跨门槛取高：``(低, 高, 取谁)``。三对相邻档位，逐对写进提示词与测试。
ESCALATION_RULES: tuple[tuple[str, str, str], ...] = (
    ("p0", "p1", "p0"),
    ("p1", "p2", "p1"),
    ("p2", "p3", "p2"),
)
ESCALATION_PRINCIPLE = "不确定时按跨门槛取高"
#: AC-22 的 file 判据路径；提示词原文由 :func:`prompt_problems` 逐字核对。
PROMPT_PATH = Path("src") / "codist" / "prompts" / "review.md"

P2_SCHEMA = "codist/p2-debt@1"
P2_PATH = Path("reviews") / "P2-DEBT.json"
#: open / closed / debt / argued / waived 五态：
#:
#: - ``debt`` 只对 P3 有意义（P3 挂账）；
#: - ``argued`` 是 argue 占位（REQ-137）：状态改了但**不算已清**（AC-162/c2）；
#: - ``waived`` 是 operator 显式豁免入账（closure_gate 的唯一豁免出口）。
DEBT_STATUSES = frozenset({"open", "closed", "debt", "argued", "waived"})
#: 唯一表示“已清”的状态字面量；查询、核销、收口门都用它，不在各处重写。
#: ``argued`` **不在**这里：argue 只改状态、不改变结论，裁决前不得当已清。
CLOSED_STATUS = "closed"
#: 视为已解除阻塞的状态：closed 是修复，waived 是 operator 显式豁免入账。
CLEARED_STATUSES = frozenset({CLOSED_STATUS, "waived"})
DEBT_ITEM_KEYS = frozenset(
    {"id", "severity", "status", "owner", "due", "artifact", "summary"}
)
#: ``waived`` 必须带的豁免事实：授权来源 + 到期（带时区）。缺一即形状不成立。
DEBT_ITEM_OPTIONAL = frozenset({"waiver"})
WAIVER_AUTHORIZATION = re.compile(r"operator@[^:\s]+:\S.*\Z")

#: 三道门闭集（REQ-131）。
GATES = ("registration", "dispatch", "closure")
#: 每道门只会给这三种结论：pass / pass-with-notes / fail。
GATE_VERDICTS = ("pass", "pass-with-notes", "fail")
#: 门判定里会用到的码（都是既有码表里登记过的；闸门不发明新码）。
GATE_CODES = frozenset({
    "E_DECISION_MISSING",
    "E_FIELD_MISSING",
    "E_FIELD_OUT_OF_RANGE",
    "E_MILESTONE_NOT_READY",
    "E_PLACEHOLDER_MISSING",
    "E_REVIEW_DEBT_SHAPE",
    "E_REVIEW_RECORD_STALE",
    "E_TYPE_MISMATCH",
})


def escalate(left: str, right: str) -> str:
    """跨门槛取高：``p0/p1``→p0、``p1/p2``→p1、``p2/p3``→p2。

    实现按 :data:`SEVERITIES` 的固定顺序取更高档，而不是查表；这样 ``p2/p3``
    永远不会返回 p3，p2 不可能被“取高”降级。档位越界直接 ``ValueError``。
    """
    for value in (left, right):
        if value not in SEVERITY_SET:
            raise ValueError(f"severity {value!r} 不在闭集 {list(SEVERITIES)}")
    return SEVERITIES[min(SEVERITIES.index(left), SEVERITIES.index(right))]


def escalation_phrase(low: str, high: str, chosen: str) -> str:
    """提示词里逐字核对的跨门槛句子，例如 ``P2/P3 取 P2``。"""
    return f"{low.upper()}/{high.upper()} 取 {chosen.upper()}"


def prompt_problems(text: str) -> list[str]:
    """AC-22：提示词是否仍与 :data:`SEVERITY_POLICY` / :data:`ESCALATION_RULES` 同源。

    返回缺失项的说明列表；空列表 = 四档标签与口径标记、跨门槛原则与三对取高
    句子都逐字存在。这里不解析散文、不做同义词替换：判据就是“原文包含”。
    """
    problems: list[str] = []
    if ESCALATION_PRINCIPLE not in text:
        problems.append(f"缺跨门槛总则：{ESCALATION_PRINCIPLE}")
    if "跨门槛" not in text:
        problems.append("缺「跨门槛」原文（AC-22 的 file.contains 判据）")
    for severity in SEVERITIES:
        policy = SEVERITY_POLICY[severity]
        label = str(policy["label"])
        if label not in text:
            problems.append(f"缺 {label} 档标签")
        # 逐档绑定完整口径：只查“标记在全文出现”无法发现 P1 行被改成“不阻塞”。
        statement = str(policy["statement"])
        if statement not in text:
            problems.append(f"缺 {label} 档完整口径：{statement}")
        for marker in policy["markers"]:
            if marker not in text:
                problems.append(f"缺 {label} 口径标记：{marker}")
    for low, high, chosen in ESCALATION_RULES:
        phrase = escalation_phrase(low, high, chosen)
        if phrase not in text:
            problems.append(f"缺跨门槛取高原文：{phrase}")
    return problems



def finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def load(root: str | Path) -> dict[str, Any] | None:
    path = Path(root) / PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


def rows(root: str | Path) -> list[dict[str, Any]]:
    """可枚举的债务行；没有清单时返回空列表（不是"已清账"）。"""
    document = load(root)
    items = document.get("items") if isinstance(document, dict) else None
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def outstanding(root: str | Path) -> list[dict[str, Any]]:
    return [row for row in rows(root) if row.get("status") in ("placeholder", "unreviewed")]


def known_artifacts(root: str | Path) -> dict[str, set[tuple[str, int]]]:
    """按 kind 收集真实存在的 ``(id, rev)``：PRD registry、图纸正文、ARCH 事件。"""
    root = Path(root)
    known: dict[str, set[tuple[str, int]]] = {kind: set() for kind in KINDS}
    registry = root / "prd" / "REGISTRY.json"
    try:
        entries = json.loads(registry.read_text(encoding="utf-8")).get("entries") or []
    except (OSError, ValueError, UnicodeError, AttributeError):
        entries = []
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("prd_id"), str):
            revision = entry.get("revision")
            if isinstance(revision, int) and not isinstance(revision, bool):
                known["prd"].add((entry["prd_id"], revision))
    for path in sorted((root / "drawings").glob("*.md")):
        try:
            block, findings = parse_drawing(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or findings:
            continue
        drawing_id, revision = block.get("drawing_id"), block.get("revision")
        if isinstance(drawing_id, str) and isinstance(revision, int):
            known["drawing"].add((drawing_id, revision))
    try:
        from .ledger_store import events as read_events
        raw_events = read_events(root)
    except Exception:  # noqa: BLE001 - 账本读不了时 arch 条目按"未知"处理
        raw_events = []
    for event in raw_events:
        payload = event.get("payload") if isinstance(event, dict) else None
        if not isinstance(payload, dict):
            continue
        if event.get("type") == "arch.registered":
            arch_id, revision = payload.get("arch_id"), payload.get("revision")
            if isinstance(arch_id, str) and isinstance(revision, int):
                known["arch"].add((arch_id, revision))
        elif event.get("type") == "drawing.validated":
            # 历史 revision 也是真实制品：图纸升版后，旧版本的债务条目仍然成立。
            drawing_id, revision = payload.get("drawing_id"), payload.get("revision")
            if isinstance(drawing_id, str) and isinstance(revision, int):
                known["drawing"].add((drawing_id, revision))
    for path in sorted((root / "arch").glob("ARCH-*.md")):
        try:
            block, findings = parse_arch(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or findings:
            continue
        arch_id, revision = block.get("arch_id"), block.get("revision")
        if isinstance(arch_id, str) and isinstance(revision, int):
            known["arch"].add((arch_id, revision))
    return known


def _parse_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validate(
    root: str | Path, document: Any, *, known: dict[str, set[tuple[str, int]]] | None = None
) -> list[dict[str, str]]:
    """形状 + 引用 + 覆盖三项；返回 findings（空 = 可交）。"""
    findings: list[dict[str, str]] = []
    if not isinstance(document, dict):
        return [finding("E_REVIEW_DEBT_SHAPE", "/", f"{PATH.as_posix()} 缺失或不是 JSON 对象")]
    if document.get("schema") != SCHEMA:
        findings.append(finding("E_REVIEW_DEBT_SHAPE", "/schema", f"schema 必须是 {SCHEMA}"))
    for key in ("owner", "updated_at", "items"):
        if key not in document:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"/{key}", f"缺少 {key}"))
    if not isinstance(document.get("owner"), str) or not document["owner"].strip():
        findings.append(finding("E_REVIEW_DEBT_SHAPE", "/owner", "owner 必须是非空字符串"))
    items = document.get("items")
    if not isinstance(items, list) or not items:
        findings.append(finding(
            "E_REVIEW_DEBT_COVERAGE", "/items",
            "items 必须是非空数组：没有清单不能声称已清账",
        ))
        return findings
    known = known if known is not None else known_artifacts(root)
    covered: dict[str, set[str]] = {kind: set() for kind in KINDS}
    for index, item in enumerate(items):
        path = f"/items/{index}"
        if not isinstance(item, dict):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", path, "债务条目必须是对象"))
            continue
        missing = sorted(ITEM_KEYS - set(item))
        extra = sorted(set(item) - ITEM_KEYS)
        if missing or extra:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", path,
                                    f"字段不匹配：缺 {missing}，多 {extra}"))
        status = item.get("status")
        if not isinstance(status, str) or status not in STATUSES:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/status",
                                    f"status 必须是 {sorted(STATUSES)} 之一"))
        if not _parse_date(item.get("due")):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/due",
                                    "due 必须是 YYYY-MM-DD 形式的日期"))
        for key in ("owner", "reason", "target_milestone"):
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/{key}",
                                        f"{key} 必须是非空字符串"))
        artifact = item.get("artifact")
        if not isinstance(artifact, dict) or set(artifact) != ARTIFACT_KEYS:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/artifact",
                                    f"artifact 必须恰好是 {sorted(ARTIFACT_KEYS)}"))
            continue
        kind = artifact.get("kind")
        if kind not in KINDS:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/artifact/kind",
                                    f"kind 必须是 {list(KINDS)} 之一"))
            continue
        artifact_id, revision = artifact.get("id"), artifact.get("rev")
        if not isinstance(artifact_id, str) or not isinstance(revision, int) or isinstance(revision, bool):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/artifact",
                                    "artifact 的 id 必须是字符串、rev 必须是整数"))
            continue
        if (artifact_id, revision) not in known[kind]:
            findings.append(finding(
                "E_REVIEW_DEBT_UNKNOWN", f"{path}/artifact",
                f"{kind} {artifact_id} rev{revision} 不是已注册制品",
            ))
            continue
        covered[kind].add(artifact_id)
    for kind in ("prd", "arch"):
        if not covered[kind]:
            findings.append(finding(
                "E_REVIEW_DEBT_COVERAGE", "/items",
                f"清单里没有 {kind} 条目：历史评审债务不能不登记就消失",
            ))
    for drawing_id, _revision in sorted(known["drawing"]):
        if drawing_id not in covered["drawing"]:
            findings.append(finding(
                "E_REVIEW_DEBT_COVERAGE", "/items",
                f"已注册图纸 {drawing_id} 不在债务清单里：要么登记债务，要么写明已评审",
            ))
    return findings


def check(root: str | Path) -> list[dict[str, str]]:
    return validate(root, load(root))


# --------------------------------------------------------------------------- #
# P0–P3 收口债：读取、形状、核销、收口门
# --------------------------------------------------------------------------- #

def p2_path(root: str | Path) -> Path:
    return Path(root) / P2_PATH


def _read_p2(root: str | Path) -> tuple[Any, bool]:
    """返回 ``(document, present)``；``present=False`` 表示没有欠账清单。

    没有文件按“没有登记 p2 债务”处理（空清单），因为 ``closed`` 夹具与真实仓库
    都不必先造一份空表；文件存在但读不了/不是对象由 :func:`validate_p2` 判形状。
    **不读墙钟**：清单只按文件里的条目判。
    """
    path = p2_path(root)
    if not path.exists():
        return None, False
    if not path.is_file():
        # 目录、设备文件等“存在但不可读成清单”的路径必须按形状不成立拒绝，
        # 不能当成“没有登记债务”而放行（codex r1 P2）。
        return None, True
    try:
        return json.loads(path.read_text(encoding="utf-8")), True
    except (OSError, ValueError, UnicodeError):
        return None, True


def p2_document(root: str | Path) -> Any:
    return _read_p2(root)[0]


def p2_rows(root: str | Path) -> list[dict[str, Any]]:
    """p2 欠账清单的条目；文件缺失/读不了/形状不是对象时返回空列表。"""
    document = p2_document(root)
    items = document.get("items") if isinstance(document, dict) else None
    return [dict(item) for item in items if isinstance(item, dict)] \
        if isinstance(items, list) else []


def validate_p2(document: Any) -> list[dict[str, str]]:
    """``reviews/P2-DEBT.json`` 的形状判据；空列表 = 可判。

    形状不成立时**必须**拒绝收口（W-02）：记录缺 ``owner``/``due``、``status``
    不在闭集、``severity`` 越界都返回 ``E_REVIEW_DEBT_SHAPE``，而不是当成
    “没有债务”。这里只判形状，不判业务上的“P2 还开着”。
    """
    label = P2_PATH.as_posix()
    if not isinstance(document, dict):
        return [finding("E_REVIEW_DEBT_SHAPE", "/",
                        f"{label} 缺失、无法读取或不是 JSON 对象")]
    findings: list[dict[str, str]] = []
    if document.get("schema") != P2_SCHEMA:
        findings.append(finding("E_REVIEW_DEBT_SHAPE", "/schema",
                                f"schema 必须是 {P2_SCHEMA}"))
    extra_top = sorted(set(document) - {"schema", "items"})
    if extra_top:
        findings.append(finding("E_REVIEW_DEBT_SHAPE", "/",
                                f"顶层字段不匹配：多 {extra_top}"))
    items = document.get("items")
    if not isinstance(items, list):
        findings.append(finding("E_REVIEW_DEBT_SHAPE", "/items",
                                "items 必须是数组"))
        return findings
    seen: set[str] = set()
    for index, item in enumerate(items):
        path = f"/items/{index}"
        if not isinstance(item, dict):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", path,
                                    "欠账条目必须是对象"))
            continue
        missing = sorted(DEBT_ITEM_KEYS - set(item))
        extra = sorted(set(item) - DEBT_ITEM_KEYS - DEBT_ITEM_OPTIONAL)
        if missing or extra:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", path,
                                    f"字段不匹配：缺 {missing}，多 {extra}"))
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/id",
                                    "id 必须是非空字符串"))
        elif item_id in seen:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/id",
                                    f"条目 id 重复：{item_id}"))
        else:
            seen.add(item_id)
        severity = item.get("severity")
        if not isinstance(severity, str) or severity not in SEVERITY_SET:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/severity",
                                    f"severity 必须是 {list(SEVERITIES)} 之一"))
        status = item.get("status")
        if not isinstance(status, str) or status not in DEBT_STATUSES:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/status",
                                    f"status 必须是 {sorted(DEBT_STATUSES)} 之一"))
        if not _parse_date(item.get("due")):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/due",
                                    "due 必须是 YYYY-MM-DD 形式的日期"))
        for key in ("owner", "artifact", "summary"):
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/{key}",
                                        f"{key} 必须是非空字符串"))
        waived = item.get("waiver")
        if status == "waived":
            problem = _waiver_problem(waived)
            if problem:
                findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/waiver",
                                        problem))
        elif "waiver" in item:
            findings.append(finding(
                "E_REVIEW_DEBT_SHAPE", f"{path}/waiver",
                "只有 status=waived 的条目才能带 waiver：豁免入账不是普通备注",
            ))
    return findings


def _offset_time(value: Any) -> bool:
    """带时区的 ISO-8601；没有时区就判不了豁免何时到期（fail-closed）。"""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _waiver_problem(value: Any) -> str:
    """``status=waived`` 的豁免事实：operator 授权来源 + 带时区到期。"""
    if not isinstance(value, dict):
        return "status=waived 必须带 waiver={authorization,expires_at}"
    extra = sorted(set(value) - {"authorization", "expires_at", "reason"})
    if extra:
        return f"waiver 多出未登记字段 {extra}"
    authorization = value.get("authorization")
    if not isinstance(authorization, str) or WAIVER_AUTHORIZATION.fullmatch(authorization) is None:
        return "waiver.authorization 必须是 operator@<时点或决定号>:<理由>"
    if not _offset_time(value.get("expires_at")):
        return "waiver.expires_at 必须是带时区的 ISO-8601（到期判不了就不许入账）"
    return ""


def waiver_active(item: Mapping[str, Any], *, now: str | None) -> bool:
    """``status=waived`` 是否仍在有效期内；判不了到期就**不算**解除阻塞。

    ``now`` 由判定入口注入（不读墙钟，R22）；缺 ``now`` 时 fail-closed：到期判不了，
    不能拿一条也许已经过期的豁免去放行收口/派工。
    """
    if not isinstance(item, Mapping) or item.get("status") != "waived":
        return False
    if now is None:
        return False
    current = _parse_moment(now)
    waiver = item.get("waiver")
    if current is None or not isinstance(waiver, Mapping):
        return False
    expires = _parse_moment(waiver.get("expires_at"))
    if expires is None:
        return False
    return current < expires


def cleared(item: Mapping[str, Any], *, now: str | None = None) -> bool:
    """条目是否已解除阻塞：``closed`` 永真；``waived`` 只在豁免未过期时为真。"""
    if not isinstance(item, Mapping):
        return False
    status = item.get("status")
    if status == CLOSED_STATUS:
        return True
    if status == "waived":
        return waiver_active(item, now=now)
    return False


def _parse_moment(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def adjudicated_ids(root: str | Path) -> set[str] | None:
    """账本里已有 ``finding.adjudicated`` 的 fid 集合（裁决归 M7）。读不了返回 ``None``。"""
    try:
        from .ledger_store import Ledger

        events = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None
    found: set[str] = set()
    for event in events:
        if event.get("type") != "finding.adjudicated":
            continue
        payload = event.get("payload")
        if isinstance(payload, dict) and isinstance(payload.get("fid"), str):
            found.add(payload["fid"].strip().casefold())
    return found


def unadjudicated_dispute_ids(root: str | Path) -> set[str] | None:
    """有过 ``finding.disputed`` 但还没有裁决的 fid（不论当前 status）。

    argue 超期会把 status 改回 ``open``，所以“裁决前不得核销”不能只看
    ``status == argued``：必须看账本里有没有未裁决的争议。
    **账本读不了返回 ``None``**（判不了裁决状态，调用方必须拒绝核销，不能当成空集）。
    """
    try:
        from .ledger_store import Ledger

        events = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None
    disputed: set[str] = set()
    for event in events:
        if event.get("type") != "finding.disputed":
            continue
        payload = event.get("payload")
        if isinstance(payload, dict) and isinstance(payload.get("fid"), str):
            disputed.add(payload["fid"].strip().casefold())
    adjudicated = adjudicated_ids(root)
    if adjudicated is None:
        return None
    return disputed - adjudicated


def p2_problems(root: str | Path) -> tuple[list[dict[str, str]], bool]:
    """``(形状 findings, 清单是否存在)``；缺失清单返回 ``([], False)``。"""
    document, present = _read_p2(root)
    if not present:
        return [], False
    return validate_p2(document), True


def rows_by_severity(root: str | Path, severity: str) -> list[dict[str, Any]]:
    """按 severity 列全部条目（含 closed）；排序保证输出确定。"""
    if severity not in SEVERITY_SET:
        raise ValueError(f"severity {severity!r} 不在闭集 {list(SEVERITIES)}")
    return sorted(
        (row for row in p2_rows(root) if row.get("severity") == severity),
        key=lambda row: str(row.get("id")),
    )


def open_severity(
    root: str | Path, severity: str, *, now: str | None = None,
) -> list[dict[str, Any]]:
    """按 severity 列未关闭条目；``open`` 的唯一判据是 :func:`cleared`。

    ``cleared`` 的 ``waived`` 分支看 ``now``（缺 ``now`` 时到期判不了，按未清处理）；
    ``debt`` 是 P3 的挂账态，``argued`` 是被 argue 但尚未裁决的 finding——两者都仍算
    未关闭（清单里看得到），是否阻塞收口由 :func:`closure_gate` 按 severity 判。
    """
    if severity not in SEVERITY_SET:
        raise ValueError(f"severity {severity!r} 不在闭集 {list(SEVERITIES)}")
    return sorted(
        (row for row in p2_rows(root)
         if row.get("severity") == severity and not cleared(row, now=now)),
        key=lambda row: str(row.get("id")),
    )


def open_p2(root: str | Path, *, now: str | None = None) -> list[dict[str, Any]]:
    """未关闭的 p2 债；按 id 排序（确定性输出）。``now`` 用于判断豁免是否过期。"""
    return open_severity(root, "p2", now=now)


def _write_p2(root: str | Path, document: Any) -> None:
    path = p2_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    os.replace(temporary, path)


def close_p2(root: str | Path, item_id: str) -> dict[str, Any] | None:
    """核销一条 p2 债（把 ``status`` 改成 ``closed``）；找不到条目返回 ``None``。

    只做“已修”的核销：不改 ``severity``、不把 p2 改写成 p3、不读墙钟。
    形状不成立时抛 ``ValueError``（带 ``E_REVIEW_DEBT_SHAPE`` 原文），不写盘。
    """
    document, present = _read_p2(root)
    problems = validate_p2(document) if present else [
        finding("E_REVIEW_DEBT_SHAPE", "/", f"{P2_PATH.as_posix()} 缺失")
    ]
    if problems:
        raise ValueError(problems[0]["code"] + ": " + problems[0]["message"])
    for item in document["items"]:
        if item.get("id") != item_id:
            continue
        disputes = unadjudicated_dispute_ids(root)
        if disputes is None:
            raise ValueError(
                "E_LEDGER_BUSY: 账本不可读，裁决状态判不了；拒绝核销"
                "（读不到不等于没有未裁决争议）"
            )
        if str(item.get("id", "")).strip().casefold() in disputes:
            raise ValueError(
                "E_DECISION_MISSING: 有未裁决的 argue（finding.disputed 后没有 "
                "finding.adjudicated）的 finding 不得核销；M6 不裁决，裁决归 M7"
            )
        if item.get("status") != CLOSED_STATUS:
            item["status"] = CLOSED_STATUS
            _write_p2(root, document)
        return dict(item)
    return None


def closure_gate(root: str | Path, *, now: str | None = None) -> list[dict[str, str]]:
    """REQ-57 / AC-73 的收口门：p1/p2 未关闭、P3 未转欠账 → 拒。

    判据只有一条来源（``reviews/P2-DEBT.json``）：

    - 形状不成立 → :func:`validate_p2` 的 ``E_REVIEW_DEBT_SHAPE``（W-02 的负例）；
    - 没有清单 → 没有登记 p2 债务，放行（空清单不是“已清账”的声明，只是没欠账）；
    - ``status != closed`` 的 P0/P1/P2 → ``E_MILESTONE_NOT_READY`` 业务拒绝；
    - ``status == waived`` 只在 operator 豁免**未过期**时放行；``now`` 缺失或已过期
      都按未解除阻塞处理（到期判不了就不许放行）；
    - ``status == open`` 的 P3 → 必须转成 ``status=debt`` 的欠账记录（owner + due
      由形状判据强制）；只在 ``review.md`` 里写过不算。

    **没有 p2→p3 自动降级路径**：本函数只读 ``severity``，不写它；``close_p2``
    也只改 ``status``。``escalate`` 取高时 ``p2/p3`` 返回 p2。
    """
    document, present = _read_p2(root)
    if not present:
        return []
    problems = validate_p2(document)
    if problems:
        return problems
    findings: list[dict[str, str]] = []
    for index, item in enumerate(document["items"]):
        status, severity = item["status"], item["severity"]
        item_id = item["id"]
        # closed = 已修复；waived = operator 显式豁免且仍在有效期内。两者才不阻塞。
        if cleared(item, now=now):
            continue
        if severity in BLOCKING_SEVERITIES or severity in CLOSURE_DEBT_SEVERITIES:
            extra = ""
            if status == "waived":
                extra = "（waiver 已过期或 now 未注入：到期判不了就不放行）"
            elif status == "argued":
                extra = "（argue 未裁决：裁决前不得当已清）"
            findings.append(finding(
                "E_MILESTONE_NOT_READY", f"/items/{index}",
                f"{item_id}（{severity.upper()}）未关闭{extra}：P0/P1/P2 未关闭即不得收口"
                f"（REQ-57）；只能修复、operator.override 入账或裁决后核销",
            ))
        elif severity in NON_BLOCKING_SEVERITIES and status != "debt":
            findings.append(finding(
                "E_MILESTONE_NOT_READY", f"/items/{index}",
                f"{item_id}（P3）在 {P2_PATH.as_posix()} 里仍是 {status}：P3 要挂账必须"
                "转成 status=debt 且有 owner 与到期条件的欠账记录；只在 review.md "
                "里写过不算归宿",
            ))
    return findings


def severity_of(value: Any) -> str:
    """把 ``P2`` / ``p2`` 统一成闭集里的 ``p2``；越界抛 ``ValueError``。

    报告里的 severity 是 ``P0…P3``（review_schema），债务表里是 ``p0…p3``。
    唯一的口径仍是 :data:`SEVERITIES`，这里只做大小写归一，不另立档位。
    """
    text = value.lower() if isinstance(value, str) else ""
    if text not in SEVERITY_SET:
        raise ValueError(f"severity {value!r} 不在闭集 {list(SEVERITIES)}")
    return text


def gate_effects(severity: str) -> dict[str, bool]:
    """一道 severity 对三道门的效果，从既有常量派生（**没有第二张表**）。

    - P0/P1（:data:`BLOCKING_SEVERITIES`）拦注册与派工，也拦收口；
    - P2（:data:`CLOSURE_DEBT_SEVERITIES`）只拦收口，不拦注册/派工；
    - P3 的 ``debt`` 是挂账，不拦任何门（形状/状态判据在 :func:`closure_gate`）。
    """
    if severity not in SEVERITY_SET:
        raise ValueError(f"severity {severity!r} 不在闭集 {list(SEVERITIES)}")
    blocking = severity in BLOCKING_SEVERITIES
    return {
        "registration": blocking,
        "dispatch": blocking,
        "closure": blocking or severity in CLOSURE_DEBT_SEVERITIES,
    }


def gate_table() -> dict[str, dict[str, Any]]:
    """一张可打印的表：档位 → 标签 / 三道门是否拦 / 口径原文。"""
    return {
        severity: {
            "label": SEVERITY_POLICY[severity]["label"],
            "effects": gate_effects(severity),
            "statement": SEVERITY_POLICY[severity]["statement"],
        }
        for severity in SEVERITIES
    }


def finding_id(item: Any) -> str:
    """finding 的稳定债务 id：有 ``id`` 用它，否则由内容摘要派生（幂等）。"""
    if isinstance(item, dict):
        explicit = item.get("id")
        if isinstance(explicit, str) and explicit.strip():
            return explicit.strip()
        try:
            severity = severity_of(item.get("severity"))
        except ValueError:
            severity = "p2"
        seed = {
            "severity": severity,
            "code": str(item.get("code", "")),
            "path": str(item.get("path", "")),
            "message": str(item.get("message", "")),
        }
        return f"{severity.upper()}-{sha256_hex(canonical_bytes(seed))[:16]}"
    return "P2-" + sha256_hex(canonical_bytes({"item": str(item)}))[:16]


def debt_row_from_finding(
    item: dict[str, Any], *, owner: str = "supervisor", due: str = "",
    artifact: str = "",
) -> dict[str, Any]:
    """把一条 finding 落成 ``codist/p2-debt@1`` 条目（形状只在这里组装）。

    ``owner`` / ``due`` 可由 finding 自己带（``item["owner"]`` / ``item["due"]``），
    缺了就用调用方给的默认值；两者都缺时仍返回条目，但调用方必须按形状拒
    （不替人编到期日）。
    """
    try:
        severity = severity_of(item.get("severity"))
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    status = item.get("status")
    if status in ("resolved", "closed", "fixed", "cleared"):
        status = CLOSED_STATUS
    elif status in ("argued", "waived", "debt"):
        status = str(status)
    else:
        status = "open"
    row: dict[str, Any] = {
        "id": finding_id(item),
        "severity": severity,
        "status": status,
        "owner": str(item.get("owner") or owner or ""),
        "due": str(item.get("due") or due or ""),
        "artifact": str(item.get("artifact") or artifact or item.get("path") or ""),
        "summary": str(item.get("message") or item.get("summary") or item.get("code") or ""),
    }
    waiver = item.get("waiver")
    if isinstance(waiver, dict):
        row["waiver"] = dict(waiver)
    elif status == "waived":
        # 没有可核豁免事实的 waived 不能落成 waived：降回 open（仍按未清处理）。
        row["status"] = "open"
    return row


def p2_state(root: str | Path) -> dict[str, Any]:
    """区分「没有文件」与「空仓」；收口报告必须把这件事显式写出来。

    - ``absent``：``reviews/P2-DEBT.json`` 不存在（不是“已清账”）；
    - ``empty``：文件存在且 ``items == []``（空仓，合法）；
    - ``items``：文件存在且有条目；
    - ``malformed``：文件存在但读不出/形状不成立。
    """
    document, present = _read_p2(root)
    if not present:
        return {"state": "absent", "present": False, "count": 0}
    if not isinstance(document, dict) or not isinstance(document.get("items"), list):
        return {"state": "malformed", "present": True, "count": 0}
    count = len([item for item in document["items"] if isinstance(item, dict)])
    state = "empty" if count == 0 else "items"
    return {"state": state, "present": True, "count": count}


def add_rows(
    root: str | Path, rows: Iterable[dict[str, Any]], *, merge: bool = True
) -> list[dict[str, Any]]:
    """把 findings 生成的债务条目写进 ``reviews/P2-DEBT.json``（幂等）。

    - 只按 ``id`` 幂等：同一条 finding 重复登记不产生第二条；
    - **不重开已清条目**：既有 ``closed``/``waived`` 保持原状（修复不能被记录动作抹掉）；
    - ``argued`` 不被普通登记覆盖回 ``open``（argue 状态也是事实）；
    - 写盘前整份文档重过 :func:`validate_p2`，形状不成立就不写。
    """
    document, present = _read_p2(root)
    if present:
        problems = validate_p2(document)
        if problems:
            raise ValueError(problems[0]["code"] + ": " + problems[0]["message"])
    else:
        document = {"schema": P2_SCHEMA, "items": []}
    items: list[dict[str, Any]] = document["items"]
    index = {
        item.get("id"): position for position, item in enumerate(items)
        if isinstance(item, dict)
    }
    added: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        item_id = row.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            raise ValueError("债务条目的 id 必须是非空字符串")
        if item_id in index:
            position = index[item_id]
            existing = items[position]
            if merge and existing.get("status") not in CLEARED_STATUSES | {"argued"}:
                merged = dict(row)
                # 同 ID 的重复登记只能**取高**（escalate），不能把 P2 降成 P3；
                # 已 closed/waived 的条目保持原状，已 argued 的保持 argued。
                try:
                    merged["severity"] = escalate(
                        str(existing.get("severity")), str(row.get("severity"))
                    )
                except ValueError:
                    merged["severity"] = existing.get("severity")
                merged["status"] = (
                    "argued" if existing.get("status") == "argued" else row.get("status")
                )
                # 未裁决 argue 的 finding 不能靠一次重复登记变成已清。
                if merged.get("status") in ("closed", "waived"):
                    disputes = unadjudicated_dispute_ids(root)
                    if disputes is None:
                        raise ValueError(
                            "E_LEDGER_BUSY: 账本不可读，裁决状态判不了；"
                            "拒绝把债务登记成已清"
                        )
                    if item_id.strip().casefold() in disputes:
                        merged["status"] = existing.get("status")
                items[position] = merged
                added.append(dict(merged))
            continue
        index[item_id] = len(items)
        if row.get("status") in ("closed", "waived"):
            disputes = unadjudicated_dispute_ids(root)
            if disputes is None:
                raise ValueError(
                    "E_LEDGER_BUSY: 账本不可读，裁决状态判不了；拒绝登记已清条目"
                )
            if item_id.strip().casefold() in disputes:
                row = dict(row)
                row["status"] = "open"
        items.append(dict(row))
        added.append(dict(row))
    problems = validate_p2(document)
    if problems:
        raise ValueError(problems[0]["code"] + ": " + problems[0]["message"])
    if added or not present:
        _write_p2(root, document)
    return added


def set_status(root: str | Path, item_id: str, status: str) -> dict[str, Any] | None:
    """改一条债务条目的状态（argue / 超期转债都用它）；找不到返回 ``None``。

    ``closed`` / ``waived`` 是终态：这里**不**把已解除的条目改回未清；
    ``argued`` 只能落在仍未清的条目上，保证 argue 不会把 P0/P1 洗成已清。
    """
    if status not in DEBT_STATUSES:
        raise ValueError(f"status {status!r} 不在闭集 {sorted(DEBT_STATUSES)}")
    document, present = _read_p2(root)
    problems = validate_p2(document) if present else [
        finding("E_REVIEW_DEBT_SHAPE", "/", f"{P2_PATH.as_posix()} 缺失")
    ]
    if problems:
        raise ValueError(problems[0]["code"] + ": " + problems[0]["message"])
    for item in document["items"]:
        if item.get("id") != item_id:
            continue
        if item.get("status") in CLEARED_STATUSES:
            return dict(item)
        if status in ("closed", "waived"):
            disputes = unadjudicated_dispute_ids(root)
            if disputes is None:
                raise ValueError(
                    "E_LEDGER_BUSY: 账本不可读，裁决状态判不了；拒绝改判"
                )
            if str(item.get("id", "")).strip().casefold() in disputes:
                raise ValueError(
                    "E_DECISION_MISSING: 有未裁决 argue 的 finding 不得改判为 "
                    f"{status}（先由 M7 落 finding.adjudicated）"
                )
        item["status"] = status
        validate_after = validate_p2(document)
        if validate_after:
            raise ValueError(validate_after[0]["code"] + ": " + validate_after[0]["message"])
        _write_p2(root, document)
        return dict(item)
    return None


def valid_due(value: Any) -> bool:
    """到期是否是可解析的 ``YYYY-MM-DD``（P2 债必须带到期）。"""
    return _parse_date(value)


def legacy_debt_problems(root: str | Path) -> list[dict[str, str]]:
    """存量评审债（``reviews/REVIEW-DEBT.json``）的归属判据：缺 owner/到期即拒。

    没有文件 = 没有登记存量债（``[]``）；文件存在但读不出按形状拒，不静默放行。
    """
    path = Path(root) / PATH
    if not path.exists():
        return []
    document = load(root)
    if document is None:
        return [finding("E_REVIEW_DEBT_SHAPE", "/",
                        f"{PATH.as_posix()} 读不出或不是 JSON 对象")]
    items = document.get("items")
    if not isinstance(items, list):
        return [finding("E_REVIEW_DEBT_SHAPE", "/items", "items 必须是数组")]
    problems: list[dict[str, str]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            problems.append(finding("E_REVIEW_DEBT_SHAPE", f"/items/{index}",
                                    "债务条目必须是对象"))
            continue
        owner = item.get("owner")
        if not isinstance(owner, str) or not owner.strip():
            problems.append(finding(
                "E_REVIEW_DEBT_SHAPE", f"/items/{index}/owner",
                "存量债缺 owner：没有归属的债务不算登记（AC-163/c2）",
            ))
        if not _parse_date(item.get("due")):
            problems.append(finding(
                "E_REVIEW_DEBT_SHAPE", f"/items/{index}/due",
                "存量债缺到期或 due 不是 YYYY-MM-DD：到期判不了就不算登记（AC-163/c2）",
            ))
    return problems


def _rows_for_cli(root: str | Path) -> Iterable[dict[str, Any]]:
    for row in sorted(
        rows(root),
        key=lambda item: (
            str((item.get("artifact") or {}).get("kind")),
            str((item.get("artifact") or {}).get("id")),
            int((item.get("artifact") or {}).get("rev") or 0),
        ),
    ):
        artifact = row.get("artifact") or {}
        yield {
            "kind": artifact.get("kind"),
            "id": artifact.get("id"),
            "rev": artifact.get("rev"),
            "status": row.get("status"),
            "owner": row.get("owner"),
            "due": row.get("due"),
            "milestone": row.get("target_milestone"),
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.review_debt",
                                     description="历史评审债务清单")
    parser.add_argument("command", choices=("list", "check"))
    parser.add_argument("--root", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if args.command == "list":
        table = list(_rows_for_cli(args.root))
        if args.json:
            print(json.dumps(table, ensure_ascii=False, indent=2))
            return 0
        for row in table:
            print(f"{row['kind']}\t{row['id']}\trev{row['rev']}\t{row['status']}\t"
                  f"{row['owner']}\t{row['due']}\t{row['milestone']}")
        print(f"共 {len(table)} 条，其中未清 {len(outstanding(args.root))} 条")
        return 0
    findings = check(args.root)
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item['code']} {item['path']}: {item['message']}")
        if not findings:
            print(f"评审债务清单可用：{len(rows(args.root))} 条，未清 {len(outstanding(args.root))} 条")
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
