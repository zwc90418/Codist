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

M1–M3 注册的 12 张图纸与 ARCH 从未过评审；这份清单把欠着的评审登记成可枚举条目
（``codist/review-debt@1``），三条机器判据：形状合法、指向真实已注册制品、覆盖全部已注册图纸与 PRD/ARCH。

补审（retro）判定（HIST-P2-01 / HIST-P2-02）
--------------------------------------------

已注册历史版本的补审走独立记录类别（不放宽注册门，判不了即 fail-closed）：
- 有 ``codist/review@2`` 记录时按 ``verified``（字节强绑定）/``superseded``（工作稿升版后核快照与块哈希）/``unconsumed``（拒绝）判定；
- 无 @2 记录时 ``reason`` 须含真实 ``reviews/`` 或 ``dispatch/`` 证据路径，``placeholder`` 须指向合法占位文档。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
import threading
import time
from collections import Counter
from contextlib import contextmanager, nullcontext, suppress
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

from . import ledger_time_view

from . import review_schema
from .arch_schema import content_digest, parse as parse_arch
from .canonical import canonical_bytes, prd_hash, sha256_hex
from .declarations import drawing_hash as compute_drawing_hash
from .drawing_parse import parse_document as parse_drawing

SCHEMA = "codist/review-debt@1"
PATH = Path("reviews") / "REVIEW-DEBT.json"
KINDS = ("prd", "arch", "milestones", "drawing")
STATUSES = frozenset({"placeholder", "unreviewed", "reviewed"})
ITEM_KEYS = frozenset({"artifact", "status", "owner", "due", "target_milestone", "reason"})
ARTIFACT_KEYS = frozenset({"kind", "id", "rev", "hash"})

#: 补审记录未被消费的唯一拒绝码（block，不是 warning）。
RETRO_CODE = "E_REVIEW_DEBT_UNCONSUMED"
#: 补审记录证明“已评审”，不证明“通过”：三个合法结论都消费债务条目。
#: **唯一来源**是 :data:`codist.review_schema.CONCLUSIONS`。
REVIEWED_CONCLUSIONS = frozenset(review_schema.CONCLUSIONS)
#: 补审绑定状态（HIST-P2-02）。``verified`` 是原有字节强绑定；``superseded`` 是
#: 工作稿已升版后「注册快照 + 条目机器块哈希」的降级绑定；``unconsumed`` 表示两条
#: 都不成立，仍是阻塞。**降级只降字节一致性，不降 fail-closed**。
BINDING_VERIFIED = "verified"
BINDING_SUPERSEDED = "superseded"
BINDING_UNCONSUMED = "unconsumed"
#: 有效消费债务的两种绑定；``unconsumed`` 永远不是合法消费结果。
BINDINGS = (BINDING_VERIFIED, BINDING_SUPERSEDED)
#: 已注册快照的路径约定（HIST-P2-01 的判据 ①）。
SNAPSHOT_LAYOUT = {
    "arch": ("arch", ".md"),
    "prd": ("prd", ".json"),
    "drawing": ("drawings", ".json"),
}
#: ``kind`` → 注册事件类型 / 事件里的 id 键。
_EVENT_TYPE = {
    "arch": "arch.registered", "prd": "prd.registered", "drawing": "drawing.validated",
}
_EVENT_ID_KEY = {"arch": "arch_id", "prd": "prd_id", "drawing": "drawing_id"}
_EVENT_HASH_KEY = {
    "arch": "arch_hash", "prd": "prd_hash", "drawing": "drawing_hash",
}
#: ``reason`` 里的证据路径（仓库相对 POSIX）；只认 reviews/ 与 dispatch/。
_EVIDENCE_PATH = re.compile(r"(?:reviews|dispatch)/[A-Za-z0-9._/\-]+")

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
_P2_STATUS_RANK = {"open": 0, "debt": 1, "argued": 2, "waived": 3, "closed": 4}
_LAST_READ_ERR = threading.local()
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


def _check_severity(value: str) -> None:
    if value not in SEVERITY_SET:
        raise ValueError(f"severity {value!r} 不在闭集 {list(SEVERITIES)}")


def escalate(left: str, right: str) -> str:
    """跨门槛取高：``p0/p1``→p0、``p1/p2``→p1、``p2/p3``→p2。

    实现按 :data:`SEVERITIES` 的固定顺序取更高档，而不是查表；这样 ``p2/p3``
    永远不会返回 p3，p2 不可能被“取高”降级。档位越界直接 ``ValueError``。
    """
    _check_severity(left)
    _check_severity(right)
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


def _shape(path: str, message: str) -> dict[str, str]:
    return finding("E_REVIEW_DEBT_SHAPE", path, message)


def load(root: str | Path) -> dict[str, Any] | None:
    return _read_object(Path(root) / PATH)


def rows(root: str | Path) -> list[dict[str, Any]]:
    """可枚举的债务行；没有清单时返回空列表（不是"已清账"）。"""
    document = load(root)
    items = document.get("items") if isinstance(document, dict) else None
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def outstanding(root: str | Path) -> list[dict[str, Any]]:
    """未清债务：``placeholder``/``unreviewed`` **加上**补审未被消费的条目。

    ``status:"reviewed"`` 只说明“写过一份记录”，不说明记录消费了该版本：
    绑错字节、用最新 pin、coverage 漏 scope、结论 fail 都仍是未清。这里把
    ``E_REVIEW_DEBT_UNCONSUMED`` 的条目一并算进来，避免“条目状态 reviewed”
    把真实未清算成已清。
    """
    items = rows(root)
    if not items:
        return []
    unconsumed = {
        item["path"] for item in check(root)
        if item["code"] == RETRO_CODE
    }
    return [
        row for index, row in enumerate(items)
        if row.get("status") in ("placeholder", "unreviewed")
        or f"/items/{index}" in unconsumed
    ]


def known_artifacts(root: str | Path) -> dict[str, set[tuple[str, int]]]:
    """按 kind 收集真实存在的 ``(id, rev)``：PRD registry、图纸正文、ARCH 事件。"""
    root = Path(root)
    known: dict[str, set[tuple[str, int]]] = {kind: set() for kind in KINDS}
    registry = _read_object(root / "prd" / "REGISTRY.json") or {}
    entries = registry.get("entries") if isinstance(registry.get("entries"), list) else []
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("prd_id"), str):
            revision = entry.get("revision")
            if isinstance(revision, int) and not isinstance(revision, bool):
                known["prd"].add((entry["prd_id"], revision))
    for kind, folder, pattern, parser, id_key in (
        ("drawing", "drawings", "*.md", parse_drawing, "drawing_id"),
        ("arch", "arch", "ARCH-*.md", parse_arch, "arch_id"),
    ):
        for path in sorted((root / folder).glob(pattern)):
            block, _err = _parse_md_block(path, parser)
            if block is None:
                continue
            item_id, revision = block.get(id_key), block.get("revision")
            if isinstance(item_id, str) and isinstance(revision, int):
                known[kind].add((item_id, revision))
    try:
        from .ledger_store import events as read_events
        raw_events = read_events(root)
    except Exception:  # noqa: BLE001 - 账本读不了时 arch 条目按"未知"处理
        raw_events = []
    event_kinds = {"arch.registered": ("arch", "arch_id"), "drawing.validated": ("drawing", "drawing_id")}
    for event in raw_events:
        payload = event.get("payload") if isinstance(event, dict) else None
        spec = event_kinds.get(event.get("type")) if isinstance(payload, dict) else None
        if spec is None:
            continue
        item_id, revision = payload.get(spec[1]), payload.get("revision")
        if isinstance(item_id, str) and isinstance(revision, int):
            known[spec[0]].add((item_id, revision))
    return known


# --------------------------------------------------------------------------- #
# 补审（retro）：已注册历史版本的独立记录类别（HIST-P2-01）
# --------------------------------------------------------------------------- #


def snapshot_path(root: str | Path, kind: str, artifact_id: str, revision: int) -> Path | None:
    """该 ``(kind,id,rev)`` 的**注册快照**路径；没有快照约定的 kind 返回 ``None``。"""
    layout = SNAPSHOT_LAYOUT.get(kind)
    if layout is None:
        return None
    directory, suffix = layout
    return Path(root) / directory / f"{artifact_id}.rev{revision}{suffix}"


def artifact_bytes_path(
    root: str | Path, kind: str, artifact_id: str, revision: int,
) -> Path | None:
    """补审记录应绑定的**真实注册字节**：drawing 是工作稿 ``.md``，arch/prd 是快照。"""
    if kind == "drawing":
        return Path(root) / "drawings" / f"{artifact_id}.md"
    return snapshot_path(root, kind, artifact_id, revision)


def _read_object(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


def _is_sha256(value: Any) -> bool:
    """64 位小写十六进制；补审的块哈希/字节哈希都只认这一种形状。"""
    return (
        isinstance(value, str) and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def _pos_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _parse_md_block(path: Path, parser: Any, label: str = "") -> tuple[dict[str, Any] | None, str | None]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None, f"{label} 读不出"
    block, problems = parser(text)
    if block is None or problems:
        return None, f"{label} 的机器块读不出/解析不了"
    return block, None


def _resolve_binding(root: str | Path, item: Mapping[str, Any]) -> tuple[str, str | None]:
    """返回 ``(binding_mode, problem_or_none)``：单次解析工作稿并给出 fail-closed 理由。"""
    artifact = item.get("artifact")
    if not isinstance(artifact, Mapping):
        return BINDING_UNCONSUMED, "债务条目 artifact 形状不成立：补审绑定判不了（fail-closed）"
    kind, drawing_id, revision = artifact.get("kind"), artifact.get("id"), artifact.get("rev")
    if not isinstance(drawing_id, str) or not drawing_id or not _pos_int(revision):
        return BINDING_UNCONSUMED, "债务条目 artifact 形状不成立：补审绑定判不了（fail-closed）"
    if kind != "drawing":
        return BINDING_VERIFIED, None
    path = Path(root) / "drawings" / f"{drawing_id}.md"
    block, problem = _parse_md_block(path, parse_drawing, f"工作稿 {path.name}")
    if block is None:
        return BINDING_UNCONSUMED, f"补审绑定判不了：{problem}（fail-closed）"
    if block.get("drawing_id") != drawing_id:
        return BINDING_UNCONSUMED, (
            f"工作稿 drawings/{drawing_id}.md 的 drawing_id="
            f"{block.get('drawing_id')!r} 与债务条目 {drawing_id!r} 不符：补审绑定不成立"
        )
    current = block.get("revision")
    if not _pos_int(current) or current < revision:
        return BINDING_UNCONSUMED, (
            f"工作稿 {drawing_id} 的 revision={current!r} 与债务条目 rev{revision} "
            "既不相等（verified）也不更高（superseded）：补审绑定不成立"
        )
    return (BINDING_VERIFIED if current == revision else BINDING_SUPERSEDED), None


def _event_index(root: str | Path) -> dict[tuple[str, str, int], dict[str, Any]] | None:
    """``(kind,id,rev) → 注册事件 payload``；账本读不了返回 ``None``（fail-closed）。"""
    try:
        from .ledger_store import Ledger

        # 必须用 verified_events：只做结构与连续性检查的 events() 会放过
        # “seq 连续但哈希链损坏”的账本，注册事实就不再可核。
        events = Ledger(root).verified_events()
    except Exception:  # noqa: BLE001 - 读不了/验不了就判不了，调用方按不成立拒绝
        return None
    index: dict[tuple[str, str, int], dict[str, Any]] = {}
    for event in events:
        if not isinstance(event, dict):
            continue
        kind = next(
            (name for name, event_type in _EVENT_TYPE.items()
             if event_type == event.get("type")),
            None,
        )
        if kind is None:
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        artifact_id, revision = payload.get(_EVENT_ID_KEY[kind]), payload.get("revision")
        if not isinstance(artifact_id, str) or not artifact_id or not _pos_int(revision):
            continue
        index[(kind, artifact_id, revision)] = payload
    return index


def _declared_pins(
    record: Mapping[str, Any],
) -> tuple[set[tuple[str, str, int, str]], list[str]]:
    """记录声明的 pin 集合；**形状坏的 pin 不静默丢弃**，逐条报出来。"""
    input_value = record.get("input")
    pins = input_value.get("pins") if isinstance(input_value, Mapping) else None
    declared: set[tuple[str, str, int, str]] = set()
    problems: list[str] = []
    if not isinstance(pins, list):
        return declared, ["input.pins 必须是数组（没有上游也写 []）"]
    for index, pin in enumerate(pins):
        if not isinstance(pin, Mapping):
            problems.append(f"input.pins[{index}] 必须是对象")
            continue
        kind = pin.get("kind")
        if not isinstance(kind, str) or kind not in {"prd", "arch", "drawing", "milestones"}:
            problems.append(f"input.pins[{index}].kind 不合法：{kind!r}")
            continue
        digest, revision, item_id = pin.get("hash"), pin.get("rev"), pin.get("id")
        if set(pin) != {"kind", "id", "rev", "hash"} or not isinstance(item_id, str) or not item_id.strip() or not _pos_int(revision) or not _is_sha256(digest):
            problems.append(f"input.pins[{index}] 形状不合法：必须带 id/rev/64 位 hash")
            continue
        declared.add((kind, item_id, revision, digest))
    return declared, problems


def _pin_problems(
    declared: set[tuple[str, str, int, str]],
    index: Mapping[tuple[str, str, int], dict[str, Any]] | None,
) -> list[str]:
    """判据 ②：每个 pin 都必须指向**真实注册过**的上游版本，且 hash 与注册事件一致。

    补审是现在做的，评审者看到的是当前已注册的 PRD/ARCH；不再要求回填制品自己
    注册时的历史 pin（那会强迫伪造阅读对象）。但 pin 也不能乱写：``(kind,id,rev)``
    必须在已验证账本里有注册事件，``hash`` 必须等于该事件的内容哈希。
    """
    problems: list[str] = []
    for kind, artifact_id, revision, digest in sorted(declared):
        if kind not in _EVENT_HASH_KEY:
            problems.append(
                f"pin 的 kind={kind!r} 没有注册事件口径：只能钉 prd/arch/drawing 的已注册版本"
            )
            continue
        payload = (index or {}).get((kind, artifact_id, revision))
        if not isinstance(payload, Mapping):
            problems.append(
                f"pin 指向的 {kind} {artifact_id} rev{revision} 没有注册事件："
                "补审不能钉未注册的上游"
            )
            continue
        expected = payload.get(_EVENT_HASH_KEY[kind])
        if not isinstance(expected, str):
            problems.append(
                f"{kind} {artifact_id} rev{revision} 注册事件缺内容哈希：pin 不可核"
            )
        elif digest != expected:
            problems.append(
                f"pin.hash={digest} 与 {kind} {artifact_id} rev{revision} 注册事件 "
                f"{expected} 不符：上游内容变了"
            )
    return problems


def _arch_components(block: Any) -> dict[str, Mapping[str, Any]]:
    components = block.get("components") if isinstance(block, Mapping) else None
    return {
        str(item["id"]): item for item in (components or [])
        if isinstance(item, Mapping) and isinstance(item.get("id"), str)
    }


def _arch_snapshot(root: str | Path, artifact_id: str, revision: int) -> dict[str, Any] | None:
    path = snapshot_path(root, "arch", artifact_id, revision)
    return _parse_md_block(path, parse_arch)[0] if path is not None else None


def _retro_scope(
    root: str | Path,
    kind: str,
    artifact_id: str,
    revision: int,
    payload: Mapping[str, Any],
    index: Mapping[tuple[str, str, int], dict[str, Any]] | None,
) -> tuple[dict[str, set[str]], list[str]]:
    """该版本注册事件的 scope；scope 为空 = pin-only（合法）。"""
    scope: dict[str, set[str]] = {
        "anchors": set(), "req_refs": set(), "ac_refs": set(), "tasks": set(),
    }
    problems: list[str] = []
    if kind == "arch":
        current = _arch_snapshot(root, artifact_id, revision)
        if current is None:
            return scope, [f"ARCH 注册快照 {artifact_id} rev{revision} 读不出/解析不了"]
        components = _arch_components(current)
        count = payload.get("component_count")
        if isinstance(count, int) and count != len(components):
            problems.append(
                f"注册事件 component_count={count} 与快照组件数 {len(components)} 不符"
            )
        expected_digest = payload.get("arch_hash")
        if isinstance(expected_digest, str) and content_digest(current) != expected_digest:
            problems.append(
                "ARCH 快照的内容哈希与注册事件 arch_hash 不符："
                "被改写但仍可解析的快照不能当注册事实"
            )
        prior = sorted(
            item[2] for item in (index or {})
            if item[0] == "arch" and item[1] == artifact_id and item[2] < revision
        )
        previous: dict[str, Mapping[str, Any]] = {}
        if prior:
            previous_block = _arch_snapshot(root, artifact_id, prior[-1])
            previous_payload = (index or {}).get(("arch", artifact_id, prior[-1]))
            if previous_block is None:
                problems.append(
                    f"上一版 ARCH 快照 rev{prior[-1]} 读不出：判不了哪些组件是新增/改动"
                )
            elif not isinstance(previous_payload, Mapping):
                problems.append(
                    f"上一版 ARCH rev{prior[-1]} 没有注册事件：差分不能当注册事实"
                )
            elif content_digest(previous_block) != previous_payload.get("arch_hash"):
                problems.append(
                    f"上一版 ARCH 快照 rev{prior[-1]} 的内容哈希与注册事件不符："
                    "被改写的快照不能当差分基线"
                )
            else:
                previous = _arch_components(previous_block)
        changed = [
            component for identifier, component in components.items()
            if previous.get(identifier) != component
        ]
        for component in changed:
            for requirement in component.get("req_refs") or []:
                if isinstance(requirement, str) and requirement.strip():
                    scope["req_refs"].add(requirement)
    elif kind == "prd":
        path = snapshot_path(root, "prd", artifact_id, revision)
        data = _read_object(path) if path is not None else None
        current_machine = data.get("machine") if isinstance(data, Mapping) else None
        if not isinstance(current_machine, Mapping):
            return scope, [f"PRD 注册快照 {artifact_id} rev{revision} 读不出/缺 machine：范围判不了"]
        expected_digest = payload.get("prd_hash")
        if isinstance(expected_digest, str) and prd_hash(current_machine) != expected_digest:
            problems.append("PRD 快照的 machine 内容哈希与注册事件 prd_hash 不符：被改写但仍可解析的快照不能当注册事实")
        for field, key, target in (("requirements", "req_id", "req_refs"), ("acceptance", "ac_id", "ac_refs")):
            scope[target].update(
                str(item[key]) for item in current_machine.get(field) or []
                if isinstance(item, Mapping) and isinstance(item.get(key), str)
            )
    elif kind == "drawing":
        task_ids = payload.get("task_ids")
        if not isinstance(task_ids, list):
            problems.append("注册事件缺 task_ids：图纸 scope 判不了")
            task_ids = []
        tasks = {item for item in task_ids if isinstance(item, str) and item.strip()}
        scope["tasks"] |= tasks
        path = snapshot_path(root, "drawing", artifact_id, revision)
        snapshot = _read_object(path) if path is not None else None
        if snapshot is None:
            return scope, problems + [
                f"图纸注册快照 {artifact_id} rev{revision} 读不出：traces 范围判不了"
            ]
        expected_digest = payload.get("drawing_hash")
        if (
            isinstance(expected_digest, str)
            and snapshot.get("drawing_hash") != expected_digest
        ):
            problems.append(
                "图纸快照的 drawing_hash 与注册事件不符："
                "被改写但仍可解析的快照不能当 scope 事实"
            )
        expected_bytes = payload.get("json_hash")
        if isinstance(expected_bytes, str) and path is not None:
            try:
                if sha256_hex(path.read_bytes()) != expected_bytes:
                    problems.append(
                        "图纸快照的字节 sha256 与注册事件 json_hash 不符："
                        "注册事实与快照不是同一份"
                    )
            except OSError:
                problems.append("图纸快照读取失败：字节哈希无从复核")
        seen_tasks: set[str] = set()
        for task in snapshot.get("tasks") or []:
            if not isinstance(task, Mapping):
                continue
            task_id = task.get("task_id")
            if not isinstance(task_id, str):
                continue
            seen_tasks.add(task_id)
            traces = task.get("traces")
            if not isinstance(traces, Mapping):
                continue
            for field in ("req_refs", "ac_refs"):
                scope[field].update(item for item in traces.get(field) or [] if isinstance(item, str) and item.strip())
        missing = tasks - seen_tasks
        if missing:
            problems.append(
                f"图纸快照缺注册事件里的任务 {sorted(missing)}：scope 判不了"
            )
    return scope, problems


def _coverage_problems(scope: Mapping[str, set[str]], record: Mapping[str, Any]) -> list[str]:
    coverage = record.get("coverage")
    coverage = coverage if isinstance(coverage, Mapping) else {}
    problems: list[str] = []
    for field in ("anchors", "req_refs", "ac_refs", "tasks"):
        covered = coverage.get(field)
        covered_set = {
            item for item in (covered if isinstance(covered, list) else [])
            if isinstance(item, str)
        }
        missing = sorted(scope.get(field, set()) - covered_set)
        if missing:
            problems.append(
                f"coverage.{field} 缺 {missing}：没有覆盖该版本注册事件的 scope"
            )
    return problems


def _placeholder_problems(root: str | Path, item: Mapping[str, Any]) -> list[str]:
    """``status:"placeholder"`` 必须指向一份合法的占位文档。"""
    from . import review_placeholder

    artifact = item.get("artifact") or {}
    kind = str(artifact.get("kind", ""))
    artifact_id = str(artifact.get("id", ""))
    revision = artifact.get("rev")
    if not isinstance(revision, int):
        return ["status=placeholder 但 artifact.rev 不是整数"]
    path = review_placeholder.placeholder_path(root, artifact_id, revision)
    data = _read_object(path)
    if data is None:
        return [f"status=placeholder 但缺少可读的占位文档 {path.name}"]
    findings = review_placeholder.validate_placeholder(
        data,
        expect={
            "kind": kind, "id": artifact_id, "rev": revision,
            "hash": artifact.get("hash"),
        },
    )
    if not findings:
        return []
    return [f"占位文档不合法：{findings[0]['code']} {findings[0]['message']}"]


def _has_evidence_path(
    root: str | Path, reason: Any, *, allow_placeholder: bool = True,
) -> bool:
    """``reason`` 里至少有一个真实存在的 ``reviews/`` 或 ``dispatch/`` 路径。

    ``allow_placeholder=False`` 用于 ``status:"reviewed"``：占位不是评审，不能拿它
    证明“已评审”；但 successor 版本的评审记录（补偿）仍算真实证据。
    """
    if not isinstance(reason, str):
        return False
    for match in _EVIDENCE_PATH.finditer(reason):
        relative = match.group(0).rstrip(".,;:`")
        parts = relative.split("/")
        if any(part in ("", ".", "..") for part in parts):
            continue
        if not allow_placeholder and relative.endswith(".placeholder.json"):
            continue
        try:
            if (Path(root) / relative).exists():
                return True
        except OSError:
            continue
    return False


def _superseded_binding_problems(
    item: Mapping[str, Any],
    record: Mapping[str, Any],
    payload: Mapping[str, Any] | None,
) -> list[str]:
    """``superseded`` 的字节降级判据（HIST-P2-02 ①/⑤）。

    工作稿已升版，旧字节不可得，所以**不再**拿记录的 sha256 去比当前工作稿；
    改为要求「条目的机器块哈希 == 该 (id,rev) 注册事件的 drawing_hash」，并要求
    记录仍带形状合法的字节绑定凭据（sha256 / bytes_len）。这里不核快照本身：
    注册快照的存在性、drawing_hash、json_hash 由 :func:`_retro_scope` 核。
    """
    problems: list[str] = []
    artifact = item.get("artifact") or {}
    expected_digest = artifact.get("hash")
    if not _is_sha256(expected_digest):
        problems.append(
            f"债务条目 artifact.hash={expected_digest!r} 不是 64 位小写十六进制："
            "superseded 的块哈希绑定不可核"
        )
    if payload is None:
        problems.append(
            "找不到该 (kind,id,rev) 的 drawing.validated 注册事件："
            "superseded 的块哈希绑定不可核"
        )
    else:
        event_digest = payload.get("drawing_hash")
        if not isinstance(event_digest, str):
            problems.append("注册事件缺 drawing_hash：superseded 的块哈希绑定不可核")
        elif _is_sha256(expected_digest) and event_digest != expected_digest:
            problems.append(
                f"注册事件 drawing_hash={event_digest} 与债务条目 artifact.hash="
                f"{expected_digest} 不符：条目指向的不是该注册版本"
            )
    input_value = record.get("input")
    declared = input_value.get("artifact") if isinstance(input_value, Mapping) else None
    if isinstance(declared, Mapping):
        if not _is_sha256(declared.get("sha256")):
            problems.append(
                "superseded 记录缺合法 input.artifact.sha256（64 位小写十六进制）："
                "字节绑定形状不成立"
            )
        if not _pos_int(declared.get("bytes_len")):
            problems.append("superseded 记录缺合法 input.artifact.bytes_len（正整数）：字节绑定形状不成立")
    return problems


def _retro_record_problems(
    root: str | Path,
    item: Mapping[str, Any],
    record: Mapping[str, Any],
    payload: Mapping[str, Any] | None,
    index: Mapping[tuple[str, str, int], dict[str, Any]] | None,
    *,
    binding: str = BINDING_VERIFIED,
) -> list[str]:
    """@2 补审记录的判据；返回空表 = 这份记录消费了该债务。

    ``binding`` 决定字节判据走哪条路：``verified`` 仍比工作稿/快照字节；
    ``superseded`` 只比条目块哈希与注册事件、并要求字节凭据形状合法；
    ``unconsumed`` 不再做字节判据（调用方已加拒绝理由）。
    """
    artifact = item.get("artifact") or {}
    kind = str(artifact.get("kind", ""))
    artifact_id = str(artifact.get("id", ""))
    revision = artifact.get("rev")
    assert isinstance(revision, int)
    shape_problems, _canonical = review_schema.validate_report(record)
    if shape_problems:
        first = shape_problems[0]
        return [f"@2 记录形状不成立：{first['code']} {first['path']} {first['message']}"]
    problems: list[str] = []
    input_value = record.get("input")
    declared = input_value.get("artifact") if isinstance(input_value, Mapping) else None
    if not isinstance(declared, Mapping):
        return ["@2 记录缺 input.artifact：没有绑定该版本的字节"]
    mismatch = [
        key for key in ("kind", "id", "rev")
        if declared.get(key) != artifact.get(key)
    ]
    if mismatch:
        problems.append(f"@2 记录的 input.artifact 与债务条目的 {mismatch} 不一致")
    if binding == BINDING_SUPERSEDED:
        problems.extend(_superseded_binding_problems(item, record, payload))
    elif binding == BINDING_VERIFIED:
        path = artifact_bytes_path(root, kind, artifact_id, revision)
        label = "注册工作稿" if kind == "drawing" else "注册快照"
        if path is not None:
            try:
                raw = path.read_bytes()
            except OSError:
                raw = None
            if raw is None:
                problems.append(f"{label} {path.as_posix()} 读不出：判不了字节绑定")
            else:
                digest = sha256_hex(raw)
                if declared.get("sha256") != digest:
                    problems.append(
                        f"@2 记录绑定的 sha256={declared.get('sha256')} 与{label} "
                        f"{path.as_posix()} 的字节 {digest} 不符"
                    )
                if (
                    isinstance(declared.get("bytes_len"), int)
                    and declared["bytes_len"] != len(raw)
                ):
                    problems.append(
                        f"@2 记录绑定的 bytes_len={declared['bytes_len']} 与{label}的 "
                        f"{len(raw)} 不符"
                    )
                if kind == "arch":
                    snapshot = payload.get("snapshot") if isinstance(payload, Mapping) else None
                    event_digest = snapshot.get("sha256") if isinstance(snapshot, Mapping) else None
                    if isinstance(event_digest, str) and event_digest != digest:
                        problems.append(f"注册事件的快照哈希 {event_digest} 与盘上 {digest} 不符：注册事实与快照不是同一份")
                elif kind == "drawing":
                    try:
                        text = raw.decode("utf-8")
                    except UnicodeError:
                        text = ""
                    block, drawing_problems = parse_drawing(text)
                    if block is None or drawing_problems:
                        problems.append(
                            "图纸工作稿的机器块读不出/解析不了：内容哈希不可核"
                        )
                    else:
                        content = compute_drawing_hash({
                            key: value for key, value in block.items()
                            if key != "drawing_hash"
                        })
                        expected_content = payload.get("drawing_hash") if payload else None
                        if not isinstance(expected_content, str):
                            problems.append("图纸注册事件缺 drawing_hash：内容哈希不可核")
                        elif content != expected_content:
                            problems.append(
                                "图纸工作稿的 drawing_hash 与注册事件不符："
                                "工作稿不是该注册版本的内容"
                            )
    if payload is None:
        problems.append("找不到该 (kind,id,rev) 的注册事件：判不了上游 pin 与 scope")
    else:
        declared_pins, pin_shape_problems = _declared_pins(record)
        problems.extend(pin_shape_problems)
        problems.extend(_pin_problems(declared_pins, index))
        scope, scope_problems = _retro_scope(root, kind, artifact_id, revision, payload, index)
        problems.extend(scope_problems)
        problems.extend(_coverage_problems(scope, record))
    conclusion = record.get("conclusion")
    if conclusion not in REVIEWED_CONCLUSIONS:
        problems.append(
            f"conclusion={conclusion!r} 不是已评审结论：闭集是 "
            f"{sorted(REVIEWED_CONCLUSIONS)}（fail 也是已评审，不是未评审）"
        )
    return problems


def _retro_debt_findings(
    root: str | Path,
    item: Mapping[str, Any],
    path: str,
    cache: dict[str, Any],
) -> tuple[list[dict[str, str]], str | None]:
    """一条 REVIEW-DEBT 的补审判定。

    返回 ``(findings, binding)``：``binding`` 是该条目的**有效**绑定结果
    （``verified`` / ``superseded`` / ``unconsumed``）；没有 @2 记录的条目返回
    ``None``（走占位或 prose 证据类别，不参与字节绑定判定）。
    """
    artifact = item.get("artifact")
    if not isinstance(artifact, Mapping):
        return [], None
    kind = artifact.get("kind")
    artifact_id = artifact.get("id")
    revision = artifact.get("rev")
    if (
        not isinstance(kind, str) or kind not in KINDS
        or not isinstance(artifact_id, str)
        or not isinstance(revision, int) or isinstance(revision, bool)
    ):
        return [], None
    problems: list[str] = []
    record_path = Path(root) / "reviews" / f"{artifact_id}.rev{revision}.review.json"
    record = _read_object(record_path)
    is_two = isinstance(record, dict) and record.get("schema") == review_schema.SCHEMA
    is_legacy = (
        isinstance(record, dict)
        and record.get("schema") in review_schema.LEGACY_SCHEMAS
    )
    if record_path.exists() and not is_two and not is_legacy:
        problems.append(f"{record_path.name} 存在但不是 {review_schema.SCHEMA} 记录")
    placeholder = _read_object(
        Path(root) / "reviews" / f"{artifact_id}.rev{revision}.placeholder.json"
    )
    binding: str | None = None
    if is_two:
        assert isinstance(record, dict)
        binding, binding_err = _resolve_binding(root, item)
        if "event_index" not in cache:
            cache["event_index"] = _event_index(root)
        index = cache["event_index"]
        if index is None:
            problems.append("账本不可读/不可验证：判不了注册事件里的 pin 与 scope")
            payload = None
        else:
            payload = index.get((kind, artifact_id, revision))
        if binding_err is not None:
            problems.append(binding_err)
        problems.extend(_retro_record_problems(
            root, item, record, payload, index, binding=binding,
        ))
    if item.get("status") == "placeholder":
        problems.extend(_placeholder_problems(root, item))
    if not is_two:
        allow_placeholder = item.get("status") != "reviewed"
        if not _has_evidence_path(
            root, item.get("reason"), allow_placeholder=allow_placeholder,
        ):
            if item.get("status") == "reviewed" and placeholder is not None:
                problems.append(
                    "status=reviewed 但该版本只有 placeholder、没有 @2 记录："
                    "指向占位不成立"
                )
            else:
                problems.append(
                    "没有 @2 记录，且 reason 里没有真实存在的 "
                    "reviews/ 或 dispatch/ 证据路径"
                )
    if not problems:
        return [], binding
    return (
        [finding(RETRO_CODE, path, "；".join(dict.fromkeys(problems)))],
        BINDING_UNCONSUMED if is_two else None,
    )


def binding_of(
    root: str | Path,
    item: Mapping[str, Any],
    *,
    cache: dict[str, Any] | None = None,
) -> str | None:
    """单个债务条目的有效补审绑定；没有 @2 记录返回 ``None``。

    这是 ``--json`` 里 ``binding`` 字段的唯一来源：``verified`` / ``superseded``
    是消费了债务的两种绑定，``unconsumed`` 是拒绝（fail-closed）。
    """
    findings, binding = _retro_debt_findings(
        root, item, "/", cache if cache is not None else {},
    )
    return binding


def binding_report(root: str | Path) -> dict[int, str]:
    """``items`` 下标 → 有效绑定；只包含有 @2 记录的条目（按原顺序确定）。"""
    document = load(root)
    items = document.get("items") if isinstance(document, dict) else None
    if not isinstance(items, list):
        return {}
    cache: dict[str, Any] = {}
    return {
        index: binding
        for index, item in enumerate(items)
        if isinstance(item, dict) and (binding := binding_of(root, item, cache=cache)) is not None
    }


def _check_common_item(
    item: Mapping[str, Any], path: str, required: frozenset[str], optional: frozenset[str],
    statuses: frozenset[str], text_keys: tuple[str, ...],
) -> list[dict[str, str]]:
    problems: list[dict[str, str]] = []
    missing, extra = sorted(required - set(item)), sorted(set(item) - required - optional)
    if missing or extra:
        problems.append(_shape(path, f"字段不匹配：缺 {missing}，多 {extra}"))
    status = item.get("status")
    if not isinstance(status, str) or status not in statuses:
        problems.append(_shape(f"{path}/status", f"status 必须是 {sorted(statuses)} 之一"))
    if not _parse_date(item.get("due")):
        problems.append(_shape(f"{path}/due", "due 必须是 YYYY-MM-DD 形式的日期"))
    for key in text_keys:
        value = item.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(_shape(f"{path}/{key}", f"{key} 必须是非空字符串"))
    return problems


def _parse_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validate(
    root: str | Path,
    document: Any,
    *,
    known: dict[str, set[tuple[str, int]]] | None = None,
    retro: bool = True,
) -> list[dict[str, str]]:
    """形状 + 引用 + 覆盖三项，外加补审记录消费判定；返回 findings（空 = 可交）。

    ``retro=False`` 只跳过补审消费判定，用于“清单本身形状/覆盖是否成立”的独立检查；
    默认 ``True``，CLI 与任何真正的清账判定都必须走默认值。
    """
    findings: list[dict[str, str]] = []
    if not isinstance(document, dict):
        return [_shape("/", f"{PATH.as_posix()} 缺失或不是 JSON 对象")]
    if document.get("schema") != SCHEMA:
        findings.append(_shape("/schema", f"schema 必须是 {SCHEMA}"))
    for key in ("owner", "updated_at", "items"):
        if key not in document:
            findings.append(_shape(f"/{key}", f"缺少 {key}"))
    if not isinstance(document.get("owner"), str) or not document["owner"].strip():
        findings.append(_shape("/owner", "owner 必须是非空字符串"))
    items = document.get("items")
    if not isinstance(items, list) or not items:
        findings.append(finding(
            "E_REVIEW_DEBT_COVERAGE", "/items",
            "items 必须是非空数组：没有清单不能声称已清账",
        ))
        return findings
    known = known if known is not None else known_artifacts(root)
    covered: dict[str, set[str]] = {kind: set() for kind in KINDS}
    cache: dict[str, Any] = {}
    for index, item in enumerate(items):
        path = f"/items/{index}"
        if not isinstance(item, dict):
            findings.append(_shape(path, "债务条目必须是对象"))
            continue
        findings.extend(_check_common_item(item, path, ITEM_KEYS, frozenset(), STATUSES, ("owner", "reason", "target_milestone")))
        artifact = item.get("artifact")
        if not isinstance(artifact, dict) or set(artifact) != ARTIFACT_KEYS:
            findings.append(_shape(f"{path}/artifact", f"artifact 必须恰好是 {sorted(ARTIFACT_KEYS)}"))
            continue
        kind = artifact.get("kind")
        if kind not in KINDS:
            findings.append(_shape(f"{path}/artifact/kind", f"kind 必须是 {list(KINDS)} 之一"))
            continue
        artifact_id, revision = artifact.get("id"), artifact.get("rev")
        if not isinstance(artifact_id, str) or not isinstance(revision, int) or isinstance(revision, bool):
            findings.append(_shape(f"{path}/artifact", "artifact 的 id 必须是字符串、rev 必须是整数"))
            continue
        if (artifact_id, revision) not in known[kind]:
            findings.append(finding(
                "E_REVIEW_DEBT_UNKNOWN", f"{path}/artifact",
                f"{kind} {artifact_id} rev{revision} 不是已注册制品",
            ))
            continue
        covered[kind].add(artifact_id)
        if retro:
            retro_findings, _binding = _retro_debt_findings(root, item, path, cache)
            findings.extend(retro_findings)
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


def check(root: str | Path, *, retro: bool = True) -> list[dict[str, str]]:
    return validate(root, load(root), retro=retro)


# --------------------------------------------------------------------------- #
# P0–P3 收口债：读取、形状、核销、收口门
# --------------------------------------------------------------------------- #

def p2_path(root: str | Path) -> Path:
    return Path(root) / P2_PATH


def _pending_path(root: str | Path) -> Path:
    return p2_path(root).with_name(P2_PATH.name + ".pending")


def _drop_pending(root: str | Path) -> None:
    with suppress(OSError):
        _pending_path(root).unlink(missing_ok=True)


def _pending_text(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _p2_snap(root: str | Path, *, read: bool = True) -> tuple[Any, tuple[int, int, int, int] | None, str | None, bool]:
    path = p2_path(root)
    try:
        st = path.stat()
        if not stat.S_ISREG(st.st_mode):
            return None, None, None, True
        sig = (st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size)
        raw = path.read_text(encoding="utf-8") if read else None
    except FileNotFoundError:
        return None, None, None, False
    except UnicodeError:
        return None, sig, None, True
    try:
        return (json.loads(raw) if raw is not None else None), sig, raw, True
    except (ValueError, RecursionError):
        return None, sig, raw, True


def _read_p2_raw(root: str | Path) -> tuple[Any, bool]:
    return _p2_snap(root)[::3]


def _project_pending(
    root: str | Path, raw_pending: str, current: Any, present: bool, *, store: Any = None,
) -> tuple[dict[str, Any], bool, list[dict[str, Any]], int, str]:
    """严格解析 WAL 并按已验证账本计算内存投影；不写盘、不删 WAL。"""
    records = json.loads(raw_pending)
    keys = {"fid", "review_id", "event_type", "match_review", "prev_status"}
    if not isinstance(records, list) or not records:
        raise ValueError("E_REVIEW_DEBT_SHAPE: 恢复记录格式损坏（已保留恢复记录）")
    for rec in records:
        if (not isinstance(rec, dict) or set(rec) != keys or type(rec["match_review"]) is not bool
                or any(not isinstance(rec[k], str) or not rec[k].strip() for k in ("fid", "review_id", "event_type", "prev_status"))
                or rec["prev_status"] not in DEBT_STATUSES - CLEARED_STATUSES):
            raise ValueError("E_REVIEW_DEBT_SHAPE: 恢复记录字段类型或状态非法（已保留恢复记录）")
    from .ledger_store import Ledger
    events = (store if store is not None else Ledger(root)).verified_events()
    if not present:
        raise ValueError(f"E_REVIEW_DEBT_SHAPE: 存在待恢复争议记录但 {P2_PATH.as_posix()} 缺失（已保留恢复记录）")
    _check_p2(current)
    items = [dict(item) for item in current["items"]]
    changed, unmatched = False, []
    for rec in records:
        pos, row = _find_p2_row(items, rec["fid"])
        if row is None:
            unmatched.append(rec)
            continue
        persisted = bool(_filter_disputes(events, rec["event_type"], rec["fid"], rec["review_id"], rec["match_review"]))
        target = "argued" if persisted else rec["prev_status"]
        if (persisted and row.get("status") not in CLEARED_STATUSES | {"argued"}) or (not persisted and row.get("status") == "argued"):
            items[pos] = {**row, "status": target}
            changed = True
    merged = {"schema": P2_SCHEMA, "items": items}
    if changed:
        _check_p2(merged)
    err = f"E_REVIEW_DEBT_SHAPE: 待恢复争议条目不在 {P2_PATH.as_posix()}（{', '.join(r['fid'] for r in unmatched)}），已保留恢复记录" if unmatched else ""
    return merged, changed, unmatched, len(records), err


def reconcile_pending(root: str | Path, *, store: Any = None, locked: bool = False) -> None:
    """持债表锁按已验证账本落盘恢复并清理 WAL；未匹配或验链拒绝保留记录并报错。"""
    pending_file = _pending_path(root)
    if not pending_file.exists():
        return
    with (nullcontext(p2_path(root)) if locked else _p2_lock(root)) as path:
        raw_pending = _pending_text(pending_file)
        if raw_pending is None:
            return
        current, present = _read_p2_raw(root)
        merged, changed, unmatched, total, err = _project_pending(root, raw_pending, current, present, store=store)
        if changed:
            _replace_p2(path, merged)
        if unmatched:
            if len(unmatched) != total:
                _replace_p2(pending_file, unmatched)
            raise ValueError(err)
        pending_file.unlink(missing_ok=True)


def _read_p2(root: str | Path, *, locked: bool = False) -> tuple[Any, bool]:
    """返回 ``(document, present)``；``locked=False`` 只读一致投影不写盘，``locked=True`` 持锁落盘恢复。"""
    if locked:
        reconcile_pending(root, locked=True)
        return _read_p2_raw(root)
    pend_file = _pending_path(root)
    for _ in range(16):
        pend1 = _pending_text(pend_file)
        doc1, st1, raw1, pres1 = _p2_snap(root)
        pend2 = _pending_text(pend_file)
        if pend1 is None and pend2 is None:
            has_argued = isinstance(doc1, dict) and isinstance(doc1.get("items"), list) and any(isinstance(i, dict) and i.get("status") == "argued" for i in doc1["items"])
            if not has_argued or (_p2_snap(root, read=False)[1::2] == (st1, pres1) and raw1 is not None and st1 is not None and len(raw1.encode("utf-8")) <= st1[3]):
                return doc1, pres1
            continue
        snap = (st1, raw1, pres1)
        if pend1 != pend2 or _p2_snap(root)[1:] != snap: continue
        try: reconciled, _changed, _unmatched, _total, err = _project_pending(root, pend2, doc1, pres1)
        except ValueError:
            if _pending_text(pend_file) != pend2 or _p2_snap(root)[1:] != snap: continue
            raise
        if _pending_text(pend_file) != pend2 or _p2_snap(root)[1:] != snap: continue
        if err: raise ValueError(err)
        return reconciled, True
    raise OSError("E_LEDGER_BUSY: 债表与恢复记录在并发写入中持续变化，无法获取一致快照")


def _read_p2_checked(root: str | Path) -> tuple[Any, bool, list[dict[str, str]]]:
    try: document, present = _read_p2(root)
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raw, code = str(exc), getattr(exc, "code", None)
        if isinstance(code, str) and code:
            return None, True, [finding(code, "/ledger", f"{P2_PATH.as_posix()} 待恢复争议对账失败（账本验链拒绝）：{raw}")]
        head, sep, detail = raw.partition(": ")
        return None, True, [finding(head, "/", detail) if (sep and head.startswith("E_")) else _shape("/", f"{P2_PATH.as_posix()} 读取或对账失败：{raw}")]
    return document, present, (validate_p2(document) if present else [])


def _read_p2_tolerant(root: str | Path) -> tuple[Any, bool]:
    doc, present, problems = _read_p2_checked(root)
    _LAST_READ_ERR.problems = problems if (present and doc is None) else ()
    return doc, present


def _check_p2_read(document: Any, present: bool) -> None:
    probs = getattr(_LAST_READ_ERR, "problems", ())
    _LAST_READ_ERR.problems = ()
    if present and document is None and probs and probs[0].get("code") != "E_REVIEW_DEBT_SHAPE":
        code, msg = probs[0]["code"], probs[0]["message"]
        raise (OSError if code == "E_LEDGER_BUSY" else ValueError)(f"{code}: {msg}")
    _check_p2(document)


def p2_document(root: str | Path) -> Any:
    return _read_p2_tolerant(root)[0]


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
        return [_shape("/", f"{label} 缺失、无法读取或不是 JSON 对象")]
    findings: list[dict[str, str]] = []
    if document.get("schema") != P2_SCHEMA:
        findings.append(_shape("/schema", f"schema 必须是 {P2_SCHEMA}"))
    extra_top = sorted(set(document) - {"schema", "items"})
    if extra_top:
        findings.append(_shape("/", f"顶层字段不匹配：多 {extra_top}"))
    items = document.get("items")
    if not isinstance(items, list):
        findings.append(_shape("/items", "items 必须是数组"))
        return findings
    seen: set[str] = set()
    for index, item in enumerate(items):
        path = f"/items/{index}"
        if not isinstance(item, dict):
            findings.append(_shape(path, "欠账条目必须是对象"))
            continue
        findings.extend(_check_common_item(item, path, DEBT_ITEM_KEYS, DEBT_ITEM_OPTIONAL, DEBT_STATUSES, ("owner", "artifact", "summary")))
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            findings.append(_shape(f"{path}/id", "id 必须是非空字符串"))
        elif item_id in seen:
            findings.append(_shape(f"{path}/id", f"条目 id 重复：{item_id}"))
        else:
            seen.add(item_id)
        severity = item.get("severity")
        if not isinstance(severity, str) or severity not in SEVERITY_SET:
            findings.append(_shape(f"{path}/severity", f"severity 必须是 {list(SEVERITIES)} 之一"))
        status = item.get("status")
        waived = item.get("waiver")
        if status == "waived":
            problem = _waiver_problem(waived)
            if problem:
                findings.append(_shape(f"{path}/waiver", problem))
        elif "waiver" in item:
            findings.append(_shape(f"{path}/waiver", "只有 status=waived 的条目才能带 waiver：豁免入账不是普通备注"))
    return findings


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
    if ledger_time_view.parse_at(value.get("expires_at")) is None or not isinstance(value.get("expires_at"), str):
        return "waiver.expires_at 必须是带时区的 ISO-8601（到期判不了就不许入账）"
    return ""


def waiver_active(item: Mapping[str, Any], *, now: str | None) -> bool:
    """``status=waived`` 是否仍在有效期内；判不了到期就**不算**解除阻塞。

    ``now`` 由判定入口注入（不读墙钟，R22）；缺 ``now`` 时 fail-closed：到期判不了，
    不能拿一条也许已经过期的豁免去放行收口/派工。
    """
    if not isinstance(item, Mapping) or item.get("status") != "waived":
        return False
    waiver = item.get("waiver")
    expires = waiver.get("expires_at") if isinstance(waiver, Mapping) else None
    return isinstance(now, str) and isinstance(expires, str) and ledger_time_view.is_unexpired(expires, at=now)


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


def _ledger_fids(root: str | Path, event_type: str) -> set[str] | None:
    try:
        from .ledger_store import Ledger
        events = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None
    return {
        event["payload"]["fid"].strip().casefold()
        for event in events
        if event.get("type") == event_type
        and isinstance(event.get("payload"), dict)
        and isinstance(event["payload"].get("fid"), str)
    }


def adjudicated_ids(root: str | Path) -> set[str] | None:
    """账本里已有 ``finding.adjudicated`` 的 fid 集合（裁决归 M7）。读不了返回 ``None``。"""
    return _ledger_fids(root, "finding.adjudicated")


def unadjudicated_dispute_ids(root: str | Path) -> set[str] | None:
    """有过 ``finding.disputed`` 但还没有裁决的 fid（不论当前 status）。读不了返回 ``None``。"""
    disputed = _ledger_fids(root, "finding.disputed")
    adjudicated = adjudicated_ids(root) if disputed is not None else None
    return None if disputed is None or adjudicated is None else disputed - adjudicated


def p2_problems(root: str | Path) -> tuple[list[dict[str, str]], bool]:
    """``(形状 findings, 清单是否存在)``；缺失清单返回 ``([], False)``。"""
    _document, present, problems = _read_p2_checked(root)
    return problems, present


def rows_by_severity(root: str | Path, severity: str) -> list[dict[str, Any]]:
    """按 severity 列全部条目（含 closed）；排序保证输出确定。"""
    _check_severity(severity)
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
    _check_severity(severity)
    return sorted(
        (row for row in p2_rows(root)
         if row.get("severity") == severity and not cleared(row, now=now)),
        key=lambda row: str(row.get("id")),
    )


def open_p2(root: str | Path, *, now: str | None = None) -> list[dict[str, Any]]:
    """未关闭的 p2 债；按 id 排序（确定性输出）。``now`` 用于判断豁免是否过期。"""
    return open_severity(root, "p2", now=now)


def _check_p2(document: Any) -> None:
    problems = validate_p2(document)
    if problems:
        raise ValueError(problems[0]["code"] + ": " + problems[0]["message"])


def _is_disputed(root: str | Path, item_id: str, detail: str) -> bool:
    disputes = unadjudicated_dispute_ids(root)
    if disputes is None:
        raise ValueError(f"E_LEDGER_BUSY: 账本不可读，裁决状态判不了；{detail}")
    return str(item_id).strip().casefold() in disputes


def _flock(fd: int, unlock: bool) -> None:
    if os.name == "nt":
        import msvcrt  # type: ignore[import-not-found]
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK if unlock else msvcrt.LK_NBLCK, 1)
    else:
        import fcntl  # type: ignore[import-not-found]
        fcntl.flock(fd, fcntl.LOCK_UN if unlock else fcntl.LOCK_EX | fcntl.LOCK_NB)


def _demote_disputed(row: Mapping[str, Any], status: str) -> dict[str, Any]:
    return {k: v for k, v in row.items() if k != "waiver"} | {"status": status}


def _merge_p2(root: str | Path, current: dict[str, Any], incoming: dict[str, Any], prev_status: str | None, touched: frozenset[str] | None, status_only: bool) -> dict[str, Any]:
    inc = {row["id"]: row for row in incoming["items"]}
    items: list[dict[str, Any]] = []
    for disk in current["items"]:
        row = inc.pop(disk["id"], None)
        if touched is None and row is not None and disk != row:
            raise OSError(f"E_LEDGER_BUSY: 并发写冲突，磁盘条目 {disk['id']} 与提交快照不一致")
        if row is None or touched is None or disk["id"] not in touched:
            items.append(dict(disk))
            continue
        d_st, i_st = str(disk["status"]), str(row["status"])
        if i_st in CLEARED_STATUSES and _is_disputed(root, disk["id"], "拒绝改判" if status_only else "拒绝登记已清条目"):
            if status_only:
                raise ValueError(f"E_DECISION_MISSING: 有未裁决 argue 的 finding 不得改判为 {i_st}（先由 M7 落 finding.adjudicated）")
            row, i_st = _demote_disputed(row, d_st), d_st
        d_rk, i_rk = _P2_STATUS_RANK[d_st], _P2_STATUS_RANK[i_st]
        if status_only:
            chosen = (_demote_disputed(disk, i_st) if i_st != "waived" else {**disk, "status": i_st}) if (d_st != CLOSED_STATUS and ((d_st not in CLEARED_STATUSES and prev_status == d_st) or i_rk > d_rk)) else dict(disk)
        else:
            take_inc = d_st != CLOSED_STATUS and (i_rk > d_rk or (d_st not in CLEARED_STATUSES and i_rk == d_rk and d_st != "argued"))
            chosen = {**(row if take_inc else disk), "severity": escalate(str(disk["severity"]), str(row["severity"]))}
            if chosen.get("status") == CLOSED_STATUS: chosen.pop("waiver", None)
        items.append(chosen)
    for row in incoming["items"]:
        if row["id"] in inc:
            disputed = not status_only and str(row["status"]) in CLEARED_STATUSES and _is_disputed(root, row["id"], "拒绝登记已清条目")
            items.append(_demote_disputed(row, "open") if disputed else dict(row))
    return {"schema": P2_SCHEMA, "items": items}


@contextmanager
def _p2_lock(root: str | Path) -> Iterator[Path]:
    path = p2_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(path.name + ".lock")
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
    deadline, locked = time.monotonic() + 10.0, False
    try:
        while not locked:
            try:
                _flock(fd, False)
                locked = True
            except (PermissionError if os.name == "nt" else BlockingIOError):
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"E_LEDGER_BUSY: {lock_path.name} 被其他写者占用超时")
                time.sleep(0.005)
        yield path
    finally:
        try:
            if locked:
                _flock(fd, True)
        finally:
            os.close(fd)


def _replace_p2(path: Path, document: Any) -> None:
    temporary = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        for attempt in range(10):
            try:
                os.replace(temporary, path)
                break
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(0.005)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _write_p2(root: str | Path, document: Any, *, prev_status: str | None = None, touched: Iterable[str] | None = None, status_only: bool = False) -> dict[str, Any]:
    _check_p2(document)
    with _p2_lock(root) as path:
        current, present = _read_p2(root, locked=True)
        merged = _merge_p2(root, (_check_p2(current), current)[1] if present else {"schema": P2_SCHEMA, "items": []}, document, prev_status, None if touched is None else frozenset(touched), status_only)
        _check_p2(merged)
        _replace_p2(path, merged)
        return merged


def _find_p2_row(items: list[dict[str, Any]], fid: str) -> tuple[int | None, dict[str, Any] | None]:
    wanted, lowered = fid.strip(), fid.strip().casefold()
    exact = next(((i, r) for i, r in enumerate(items) if str(r.get("id", "")) == wanted), None)
    return exact or next(((i, r) for i, r in enumerate(items) if str(r.get("id", "")).strip().casefold() == lowered), (None, None))


def _filter_disputes(events: Iterable[Any], event_type: str, fid: str, review_id: str, match_review: bool) -> list[dict[str, Any]]:
    wf, wr = fid.strip().casefold(), review_id.strip().casefold()
    return [ev for ev in events if isinstance(ev, dict) and ev.get("type") == event_type and isinstance(ev.get("payload"), dict)
            and str(ev["payload"].get("fid", "")).strip().casefold() == wf
            and (not match_review or str(ev["payload"].get("review_id", "")).strip().casefold() == wr)]


def _ledger_snap(store: Any) -> tuple[bool, int, tuple[str, ...]] | None:
    path = getattr(store, "path", None)
    if not isinstance(path, Path):
        return None
    arch = path.parent / "archive"
    segs = tuple(sorted(p.name for p in arch.iterdir())) if arch.is_dir() else ()
    return (True, path.stat().st_size, segs) if path.is_file() else (False, 0, segs)


def _tail_state(
    store: Any, before: tuple[bool, int, tuple[str, ...]] | None,
    next_seq: int, prev_hash: str, event_type: str, fid: str, review_id: str, match_review: bool,
) -> str:
    from .ledger_core import verify_chain
    after = None if before is None else _ledger_snap(store)
    if after is None or (after != before and (not after[0] or (after[2] == before[2] and after[1] < before[1]))):
        raise OSError("ledger snapshot unavailable or shrank")
    if after == before:
        return "not_persisted"
    with store.path.open("rb") as handle:
        handle.seek(0 if (not before[0] or after[2] != before[2]) else before[1])
        raw = handle.read()
    if raw and not raw.endswith(b"\n"):
        raise ValueError("truncated appended ledger line")
    events = [json.loads(line.decode("utf-8")) for line in raw.splitlines() if line]
    verify_chain(events, first_seq=next_seq, prev_hash=prev_hash)
    return "persisted" if _filter_disputes(events, event_type, fid, review_id, match_review) else "not_persisted"


class ArguePersistError(OSError):
    """账本追加失败且状态不可核或回滚失败时的结构化错误（不静默按已落盘处理）。"""

    def __init__(self, code: str, message: str, *, state: str, rolled_back: bool, pending: bool = False) -> None:
        self.code, self.state, self.rolled_back, self.pending = code, state, rolled_back, pending
        super().__init__(f"{code}: {message}")


def argue(
    root: str | Path, *, fid: str, review_id: str, reason: str, evidence: Sequence[str] = (),
    at: str | None = None, ledger: Any = None, actor: str = "worker", event_type: str = "finding.disputed",
    require_row: bool = True, match_review: bool = False,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """按统一锁序（账本锁→债表锁）原子完成复检、推进 argued 与落争议事件；区分已落盘/未落盘/判不了三态。"""
    from .ledger_core import ZERO_HASH
    from .ledger_store import Ledger
    clean_evidence = [item.strip() for item in evidence if isinstance(item, str) and item.strip()]
    store = ledger if ledger is not None else Ledger(root)
    has_lock = hasattr(store, "locked")
    with (store.locked() if has_lock else nullcontext()), _p2_lock(root) as path:
        if isinstance(store, Ledger):
            store.check_explicit_at(at)
        reconcile_pending(root, store=store, locked=True)
        current, present = _read_p2_raw(root)
        if present:
            _check_p2(current)
        items = current["items"] if present else []
        pos, row = _find_p2_row(items, fid)
        if row is None and require_row:
            raise ValueError(f"E_FIELD_MISSING: {fid!r} 不在 {P2_PATH.as_posix()}：先登记 finding 再 argue")
        if row is not None and str(row.get("status")) in CLEARED_STATUSES:
            raise ValueError(f"E_FIELD_OUT_OF_RANGE: {fid} 已是 {row.get('status')}：已清的 finding 不能再 argue")
        if row is not None and not clean_evidence:
            raise ValueError(f"E_FIELD_MISSING: {fid} 是已登记的 finding：argue 必须带证据引用")
        prior_events = store._write_history() if isinstance(store, Ledger) else store.verified_events()
        matched = _filter_disputes(prior_events, event_type, fid, review_id, match_review)
        next_seq = (int(prior_events[-1]["seq"]) + 1) if prior_events else 1
        prev_hash = str(prior_events[-1]["hash"]) if prior_events else ZERO_HASH
        before_snap = _ledger_snap(store)
        updated_row, wrote_debt = (dict(row) if row is not None else None), False
        if row is not None and row.get("status") != "argued":
            updated_row = {**row, "status": "argued"}
            updated_doc = {"schema": P2_SCHEMA, "items": [updated_row if i == pos else dict(item) for i, item in enumerate(items)]}
            _check_p2(updated_doc)
            if not matched:
                _replace_p2(_pending_path(root), [{"fid": fid, "review_id": review_id, "event_type": event_type, "match_review": match_review, "prev_status": str(row["status"])}])
            try:
                _replace_p2(path, updated_doc)
            except BaseException:
                if not matched:
                    with suppress(OSError):
                        disk, disk_present = _read_p2_raw(root)
                        disk_row = _find_p2_row(disk["items"], fid)[1] if disk_present and isinstance(disk, dict) and isinstance(disk.get("items"), list) else None
                        if disk_row is not None and disk_row.get("status") == row.get("status"):
                            _drop_pending(root)
                raise
            wrote_debt = not matched
        if matched:
            return (matched[0] if match_review else matched[-1]), updated_row
        try:
            payload: dict[str, Any] = {"fid": fid, "reason": reason, "review_id": review_id, **({"evidence": clean_evidence} if clean_evidence else {})}
            appended = store.append(event_type, {"role": actor, "id": "codist.review"}, {"kind": "review", "id": review_id, "rev": 1}, payload, at=at, **({"locked": True} if has_lock else {}))
        except BaseException as exc:
            if wrote_debt:
                state, verify_err = "unverified", ""
                try:
                    state = "persisted" if _filter_disputes(store.verified_events(), event_type, fid, review_id, match_review) else "not_persisted"
                except Exception as verify_exc:  # noqa: BLE001 - 二次验链失败时改以 verify_chain 核新增段尾，仍不可核才保留写前恢复记录
                    try:
                        state = _tail_state(store, before_snap, next_seq, prev_hash, event_type, fid, review_id, match_review)
                    except Exception as tail_exc:  # noqa: BLE001
                        verify_err = f"{verify_exc}; tail={tail_exc}"
                if state == "persisted":
                    _drop_pending(root)
                elif state == "not_persisted":
                    try:
                        _replace_p2(path, current)
                    except BaseException as rb_exc:
                        raise ArguePersistError("E_LEDGER_BUSY", f"追加 {event_type} 失败且回滚债表失败（已保留写前恢复记录）：{rb_exc}", state=state, rolled_back=False, pending=True) from exc
                    _drop_pending(root)
                elif isinstance(exc, Exception):
                    raise ArguePersistError("E_LEDGER_BUSY", f"追加 {event_type} 失败且二次验链与段尾核对均不可核（{verify_err}），已保留写前恢复记录，待账本恢复后自动对账", state="unverified", rolled_back=False, pending=True) from exc
            raise
        if wrote_debt:
            _drop_pending(root)
        return appended, updated_row


def close_p2(root: str | Path, item_id: str) -> dict[str, Any] | None:
    """核销一条 p2 债（把 ``status`` 改成 ``closed``）；找不到条目返回 ``None``。

    只做“已修”的核销：不改 ``severity``、不把 p2 改写成 p3、不读墙钟。
    形状不成立时抛 ``ValueError``（带 ``E_REVIEW_DEBT_SHAPE`` 原文），不写盘。
    """
    return set_status(root, item_id, CLOSED_STATUS)


def closure_gate(root: str | Path, *, now: str | None = None, snapshot: tuple[Any, bool, list[dict[str, str]]] | None = None) -> list[dict[str, str]]:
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
    document, present, problems = _read_p2_checked(root) if snapshot is None else snapshot
    if problems or not present:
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
    _check_severity(severity)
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


def code_handoff_row(did: str, target: str, fid: str, row: dict[str, Any], due: str) -> dict[str, Any]:
    artifact = f"{target}:{row['path']}"
    if type(line := row.get("line")) is int and line > 0:
        artifact += f":{line}"
    return {"id": f"{did}:{fid}", "severity": "p2", "status": "open", "owner": "supervisor", "due": due,
            "artifact": artifact, "summary": f"[{row['code']}] {row['message']}"}


def debt_row_from_finding(
    item: dict[str, Any], *, owner: str = "supervisor", due: str = "",
    artifact: str = "",
) -> dict[str, Any]:
    """把一条 finding 落成 ``codist/p2-debt@1`` 条目（形状只在这里组装）。

    ``owner`` / ``due`` 可由 finding 自己带（``item["owner"]`` / ``item["due"]``），
    缺了就用调用方给的默认值；两者都缺时仍返回条目，但调用方必须按形状拒
    （不替人编到期日）。
    """
    severity = severity_of(item.get("severity"))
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
    document, present = _read_p2_tolerant(root)
    if not present:
        return {"state": "absent", "present": False, "count": 0}
    if not isinstance(document, dict) or not isinstance(document.get("items"), list):
        return {"state": "malformed", "present": True, "count": 0}
    count = len([item for item in document["items"] if isinstance(item, dict)])
    state = "empty" if count == 0 else "items"
    return {"state": state, "present": True, "count": count}


def add_rows(root: str | Path, rows: Iterable[dict[str, Any]], *, merge: bool = True) -> list[dict[str, Any]]:
    """把 findings 生成的债务条目写进 ``reviews/P2-DEBT.json``（幂等；永久修复 closed 优先于 waived）。"""
    _LAST_READ_ERR.problems = ()
    document, present = _read_p2_tolerant(root)
    if present: _check_p2_read(document, True)
    else: document = {"schema": P2_SCHEMA, "items": []}
    items: list[dict[str, Any]] = document["items"]
    index = {item.get("id"): pos for pos, item in enumerate(items) if isinstance(item, dict)}
    added: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict): continue
        item_id = row.get("id")
        if not isinstance(item_id, str) or not item_id.strip(): raise ValueError("债务条目的 id 必须是非空字符串")
        existing = items[index[item_id]] if item_id in index else None
        if existing is not None and (not merge or (existing["status"] in CLEARED_STATUSES | {"argued"} and not (existing["status"] == "waived" and row.get("status") == CLOSED_STATUS))):
            continue
        entry = dict(row)
        if existing is not None:
            try: entry["severity"] = escalate(str(existing["severity"]), str(row.get("severity")))
            except ValueError: entry["severity"] = existing["severity"]
        if existing is None: index[item_id] = len(items); items.append(entry)
        else: items[index[item_id]] = entry
        added.append(dict(entry))
    _check_p2(document)
    if added or not present:
        merged = _write_p2(root, document, touched={row["id"] for row in added} if merge else frozenset())
        by_id = {row["id"]: row for row in merged["items"]}
        return [dict(by_id[row["id"]]) for row in added]
    return added


def set_status(root: str | Path, item_id: str, status: str) -> dict[str, Any] | None:
    """改一条债务条目的状态（argue / 超期转债 / 核销）；closed 为终态且优先于 waived。"""
    if status not in DEBT_STATUSES: raise ValueError(f"status {status!r} 不在闭集 {sorted(DEBT_STATUSES)}")
    _LAST_READ_ERR.problems = ()
    document, present = _read_p2_tolerant(root)
    if not present: raise ValueError(f"E_REVIEW_DEBT_SHAPE: {P2_PATH.as_posix()} 缺失")
    _check_p2_read(document, True)
    for item in document["items"]:
        if item.get("id") != item_id: continue
        if item.get("status") in CLEARED_STATUSES:
            if status in CLEARED_STATUSES and _is_disputed(root, item_id, "拒绝改判"):
                raise ValueError(f"E_DECISION_MISSING: 有未裁决 argue 的 finding 不得改判为 {status}（先由 M7 落 finding.adjudicated）")
            if not (item.get("status") == "waived" and status == CLOSED_STATUS): return dict(item)
        prev_status, item["status"] = str(item.get("status")), status
        if status != "waived": item.pop("waiver", None)
        merged = _write_p2(root, document, prev_status=prev_status, touched=(item_id,), status_only=True)
        return dict(next(row for row in merged["items"] if row.get("id") == item_id))
    return None


def valid_due(value: Any) -> bool:
    """到期是否是可解析的 ``YYYY-MM-DD``（P2 债必须带到期）。"""
    return _parse_date(value)


def retro_debt_problems(root: str | Path) -> list[dict[str, str]]:
    """补审消费判定的拒绝：UNCONSUMED / UNKNOWN / SHAPE / COVERAGE 均对收口门可见。"""
    return [
        item for item in check(root)
        if item["code"] in (
            RETRO_CODE,
            "E_REVIEW_DEBT_UNKNOWN",
            "E_REVIEW_DEBT_SHAPE",
            "E_REVIEW_DEBT_COVERAGE",
        )
    ]


def legacy_debt_problems(root: str | Path) -> list[dict[str, str]]:
    """存量评审债（``reviews/REVIEW-DEBT.json``）的归属判据：缺 owner/到期即拒。

    没有文件 = 没有登记存量债（``[]``）；文件存在但读不出按形状拒，不静默放行。
    这里同时并入 :func:`retro_debt_problems`：已注册历史版本的补审记录必须被消费，
    不能被“有文件就算清账”绕过（HIST-P2-01）。补审拒绝是 block，不是 warning。
    """
    path = Path(root) / PATH
    if not path.exists():
        return []
    document = load(root)
    if document is None:
        return [_shape("/", f"{PATH.as_posix()} 读不出或不是 JSON 对象")]
    items = document.get("items")
    if not isinstance(items, list):
        return [_shape("/items", "items 必须是数组")]
    problems: list[dict[str, str]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            problems.append(_shape(f"/items/{index}", "债务条目必须是对象"))
            continue
        owner = item.get("owner")
        if not isinstance(owner, str) or not owner.strip():
            problems.append(_shape(f"/items/{index}/owner", "存量债缺 owner：没有归属的债务不算登记（AC-163/c2）"))
        if not _parse_date(item.get("due")):
            problems.append(_shape(f"/items/{index}/due", "存量债缺到期或 due 不是 YYYY-MM-DD：到期判不了就不算登记（AC-163/c2）"))
    # 历史兼容：只有 {owner,due} 的裸表是“尚未填条目的占位表”，不是对某个
    # 已注册版本的债务声明；既有测试把它当空表（owner/due 校验仍跑）。真正的
    # 旧格式条目（带 reason/target_milestone/status/artifact）仍走完整形状传播。
    bare_stub_table = bool(items) and all(
        isinstance(item, dict) and set(item) <= {"owner", "due"} for item in items
    )
    if not bare_stub_table:
        problems.extend(retro_debt_problems(root))
    return problems


def _rows_for_cli(root: str | Path) -> list[dict[str, Any]]:
    """``list`` 的行：``binding`` 是 ``verified``/``superseded``/``unconsumed``，
    没有 @2 记录的条目为 ``None``（它们走占位或 prose 证据类别）。"""
    table: list[dict[str, Any]] = []
    cache: dict[str, Any] = {}
    for row in rows(root):
        artifact = row.get("artifact") or {}
        table.append({
            "kind": artifact.get("kind"),
            "id": artifact.get("id"),
            "rev": artifact.get("rev"),
            "status": row.get("status"),
            "owner": row.get("owner"),
            "due": row.get("due"),
            "milestone": row.get("target_milestone"),
            "binding": binding_of(root, row, cache=cache),
        })
    table.sort(key=lambda item: (
        str(item.get("kind")), str(item.get("id")), int(item.get("rev") or 0),
    ))
    return table


def _binding_summary(root: str | Path) -> str:
    """人读的一行补审绑定摘要；只统计有 @2 记录的条目。"""
    counts = Counter(binding_report(root).values())
    return (
        f"补审绑定：verified {counts.get(BINDING_VERIFIED, 0)} 条、"
        f"superseded {counts.get(BINDING_SUPERSEDED, 0)} 条、"
        f"unconsumed {counts.get(BINDING_UNCONSUMED, 0)} 条"
    )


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
        table = _rows_for_cli(args.root)
        if args.json:
            print(json.dumps(table, ensure_ascii=False, indent=2))
            return 0
        for row in table:
            binding = row["binding"] if row["binding"] is not None else "-"
            print(f"{row['kind']}\t{row['id']}\trev{row['rev']}\t{row['status']}\t"
                  f"{binding}\t{row['owner']}\t{row['due']}\t{row['milestone']}")
        print(f"共 {len(table)} 条，其中未清 {len(outstanding(args.root))} 条")
        print(_binding_summary(args.root))
        return 0
    findings = check(args.root)
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item['code']} {item['path']}: {item['message']}")
        if not findings:
            print(f"评审债务清单可用：{len(rows(args.root))} 条，未清 {len(outstanding(args.root))} 条")
        print(_binding_summary(args.root))
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
