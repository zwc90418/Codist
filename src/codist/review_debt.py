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
import sys
from datetime import date
from pathlib import Path
from typing import Any, Iterable

from .arch_schema import parse as parse_arch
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
#: open / closed / debt 三态；``debt`` 只对 P3 有意义（P3 挂账）。
DEBT_STATUSES = frozenset({"open", "closed", "debt"})
#: 唯一表示“已清”的状态字面量；查询、核销、收口门都用它，不在各处重写。
CLOSED_STATUS = "closed"
DEBT_ITEM_KEYS = frozenset(
    {"id", "severity", "status", "owner", "due", "artifact", "summary"}
)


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
        extra = sorted(set(item) - DEBT_ITEM_KEYS)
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
    return findings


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


def open_severity(root: str | Path, severity: str) -> list[dict[str, Any]]:
    """按 severity 列未关闭条目；``open`` 的唯一判据在 :data:`DEBT_STATUSES`。

    ``status != closed`` 即未关闭；``debt`` 是 P3 的挂账态，仍算未关闭（清单里
    看得到），是否阻塞收口由 :func:`closure_gate` 按 severity 判，不在查询里判。
    """
    if severity not in SEVERITY_SET:
        raise ValueError(f"severity {severity!r} 不在闭集 {list(SEVERITIES)}")
    return sorted(
        (row for row in p2_rows(root)
         if row.get("severity") == severity and row.get("status") != CLOSED_STATUS),
        key=lambda row: str(row.get("id")),
    )


def open_p2(root: str | Path) -> list[dict[str, Any]]:
    """未关闭的 p2 债；按 id 排序（确定性输出）。"""
    return open_severity(root, "p2")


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
        if item.get("status") != CLOSED_STATUS:
            item["status"] = CLOSED_STATUS
            _write_p2(root, document)
        return dict(item)
    return None


def closure_gate(root: str | Path) -> list[dict[str, str]]:
    """REQ-57 / AC-73 的收口门：p1/p2 未关闭、P3 未转欠账 → 拒。

    判据只有一条来源（``reviews/P2-DEBT.json``）：

    - 形状不成立 → :func:`validate_p2` 的 ``E_REVIEW_DEBT_SHAPE``（W-02 的负例）；
    - 没有清单 → 没有登记 p2 债务，放行（空清单不是“已清账”的声明，只是没欠账）；
    - ``status != closed`` 的 P0/P1/P2 → ``E_MILESTONE_NOT_READY`` 业务拒绝；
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
        if status == CLOSED_STATUS:
            continue
        if severity in BLOCKING_SEVERITIES or severity in CLOSURE_DEBT_SEVERITIES:
            findings.append(finding(
                "E_MILESTONE_NOT_READY", f"/items/{index}",
                f"{item_id}（{severity.upper()}）未关闭：P0/P1/P2 未关闭即不得收口"
                f"（REQ-57）；只能修复或 operator.override 显式豁免",
            ))
        elif severity in NON_BLOCKING_SEVERITIES and status != "debt":
            findings.append(finding(
                "E_MILESTONE_NOT_READY", f"/items/{index}",
                f"{item_id}（P3）在 {P2_PATH.as_posix()} 里仍是 {status}：P3 要挂账必须"
                "转成 status=debt 且有 owner 与到期条件的欠账记录；只在 review.md "
                "里写过不算归宿",
            ))
    return findings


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
