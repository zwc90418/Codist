"""结构重复、近似重复（REQ-77）、原子性候选（REQ-78）与盲抽取差异（REQ-81）。

全部是确定性纯函数：归一化只做去空白/标点/代码围栏/统一大小写，不引模型或向量，
不取墙钟；输出按 REQ id / 锚点排序，可复现。
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

from .canonical import content_hash

PUNCT = re.compile(r"[\s，。；：、,.!?！？；：()（）\[\]【】`*_#\-]+")
#: 并列连词：一条 requirement 里出现即可能是两个可独立验收的决定。
CONJUNCTIONS: tuple[str, ...] = ("且", "并且", "以及", "同时", "；", "或者", "或")
#: 长句门槛（字符数）；与 CONJUNCTIONS 同时命中才算「含并列连词的长句」。
LONG_STATEMENT = 30


def normalize(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return PUNCT.sub("", text).lower()


def structural(requirements: list[dict]) -> list[dict[str, str]]:
    seen: dict[str, str] = {}
    findings: list[dict[str, str]] = []
    for item in requirements:
        key = normalize(str(item.get("statement", "")))
        req = item.get("req_id")
        if key and key in seen:
            findings.append({"code": "E_REQ_DUPLICATE", "severity": "block",
                             "path": f"/requirements/{req}", "message": f"与 {seen[key]} 结构重复"})
        seen[key] = str(req)
    return findings


def near(requirements: list[dict], threshold: float = 0.9) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for i, left in enumerate(requirements):
        for right in requirements[i + 1:]:
            a, b = normalize(str(left.get("statement", ""))), normalize(str(right.get("statement", "")))
            if a and b and SequenceMatcher(None, a, b).ratio() >= threshold:
                findings.append({"code": "E_REQ_NEAR_DUPLICATE", "severity": "warn",
                                 "path": f"/requirements/{left.get('req_id')}",
                                 "message": f"与 {right.get('req_id')} 近似重复，须进评审队列"})
    return findings


def _strings(value: Any) -> list[str]:
    return [item for item in value if isinstance(item, str) and item.strip()] if isinstance(value, list) else []


def statement_obligations(statement: Any) -> list[str]:
    """把一条 REQ 正文切成可独立复核的业务义务（按 ``；`` / ``。``，去重保序）。

    只做确定性切分，不做语义判断；供评审记录逐条引用“正文义务”，避免只拿 AC 局部判据
    代替整条 REQ。太短的残句（<6 字）丢弃；最多保留 8 条。
    """
    if not isinstance(statement, str):
        return []
    parts: list[str] = []
    for chunk in re.split(r"[；。]", statement):
        text = " ".join(chunk.split()).strip(" ：:，,")
        if len(text) < 6 or text in parts:
            continue
        parts.append(text)
    return parts[:8]


def atomicity_candidates(requirements: list[dict]) -> list[dict[str, Any]]:
    """REQ-78 的机器候选：四条信号任一命中即进待处置清单，不做语义判断。

    四条信号（与 REQ-78 逐字对应）：

    - ``source_refs``：一条 REQ 有 ≥2 个源锚点；
    - ``acceptance``：一条 REQ 挂了 ≥3 条验收；
    - ``compound_sentence``：statement 是长句且含并列连词；
    - ``overlap``：与另一条 REQ 共享源锚点或验收条目。

    输出按 ``req_id`` 升序，``signals`` 按固定顺序列出，同一输入两次逐字节相同。
    """
    rows = [item for item in requirements if isinstance(item, dict)
            and isinstance(item.get("req_id"), str)]
    anchors = {row["req_id"]: _strings(row.get("source_refs")) for row in rows}
    verdicts = {row["req_id"]: _strings(row.get("acceptance")) for row in rows}
    result: list[dict[str, Any]] = []
    for row in sorted(rows, key=lambda item: item["req_id"]):
        req_id = row["req_id"]
        signals: list[str] = []
        if len(anchors[req_id]) >= 2:
            signals.append("source_refs")
        if len(verdicts[req_id]) >= 3:
            signals.append("acceptance")
        statement = row.get("statement")
        if (isinstance(statement, str) and len(statement.strip()) >= LONG_STATEMENT
                and any(word in statement for word in CONJUNCTIONS)):
            signals.append("compound_sentence")
        mine = set(anchors[req_id]) | set(verdicts[req_id])
        overlaps = sorted(
            other for other in anchors
            if other != req_id and mine & (set(anchors[other]) | set(verdicts[other]))
        )
        if overlaps:
            signals.append("overlap")
        if signals:
            result.append({"req_id": req_id, "signals": signals, "overlaps": overlaps})
    return result


def _extracted(items: Any) -> dict[str, str]:
    """把一次抽取结果收成 ``锚点 → 文本``；形状不对的条目忽略。"""
    result: dict[str, str] = {}
    if isinstance(items, dict):
        items = items.get("requirements")
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        anchor = item.get("anchor")
        text = item.get("text", item.get("statement"))
        if isinstance(anchor, str) and anchor.strip() and isinstance(text, str):
            result[anchor.strip()] = text
    return result


def extraction_diff(first: Any, second: Any) -> dict[str, Any]:
    """两次独立抽取的差异：漏抽（只第一次有）、多抽（只第二次有）、误读（同锚点文本不同）。

    只做确定性归一化；结果按 ``(anchor, kind)`` 升序，无时间戳；``input_hash`` 是
    两次输入的 canonical 内容哈希，便于复核同一份输入。同一输入两次输出逐字节相同。
    """
    before, after = _extracted(first), _extracted(second)
    items: list[dict[str, str]] = []
    for anchor in sorted(set(before) - set(after)):
        items.append({"anchor": anchor, "kind": "missed", "detail": "第二次抽取漏掉该锚点"})
    for anchor in sorted(set(after) - set(before)):
        items.append({"anchor": anchor, "kind": "extra", "detail": "第二次抽取多出该锚点"})
    for anchor in sorted(set(before) & set(after)):
        if normalize(before[anchor]) != normalize(after[anchor]):
            items.append({"anchor": anchor, "kind": "misread", "detail": "同锚点的归一化文本不同"})
    items.sort(key=lambda item: (item["anchor"], item["kind"]))
    return {
        "schema": "codist/extraction-diff@1",
        "input_hash": content_hash({"first": first, "second": second}),
        "items": items,
    }
