"""需求讨论的条款切分：列表项、表格行、规范性句子（REQ-76）。

每个 ``##``–``####`` 小节至少产出 1 条：正文里有可判条款就逐条切；只有标题、没有
正文（或正文全是代码围栏）的小节产出一条“节标题”条款。否则空小节既不能逐条判定，
也不能被原子节豁免——它连锚点都不会出现在条款清单里，回指它的 REQ 永远无人认领。
"""

from __future__ import annotations

import hashlib
import re

SECTION = re.compile(r"^#{2,4}\s+(.+?)\s*$")
BULLET = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(.+)$")
TABLE = re.compile(r"^\s*\|(.+)\|\s*$")
NORMATIVE = ("必须", "不得", "一律", "至少", "最多", "才算", "禁止", "不许", "只能")


def digest(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]


def _candidate(line: str) -> str | None:
    bullet = BULLET.match(line)
    if bullet:
        return bullet.group(1).strip()
    if TABLE.match(line):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and not all(set(cell) <= set("-: ") for cell in cells):
            return " | ".join(cells)
        return None
    stripped = line.strip()
    if stripped and not stripped.startswith(("#", ">", "```")):
        if any(word in stripped for word in NORMATIVE):
            return stripped
    return None


def _sections(text: str) -> list[dict[str, object]]:
    """按 ``##`` 切小节；围栏内的标题与内容都不算。行号保留原文行号。"""
    sections: list[dict[str, object]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = SECTION.match(line)
        if heading:
            sections.append({"title": heading.group(1).strip(), "line": number, "body": []})
        elif sections:
            sections[-1]["body"].append((number, line))
    return sections


def split(text: str) -> list[dict[str, object]]:
    """返回条款列表：``id`` 为 ``<节序号>#c<节内序号>``，同一输入逐字节稳定。

    条款号只在本节内递增：前一小节新增/删除条款不会改动后续小节的 id，
    既有判定不会因为别处改文档而集体失配。
    """
    claims: list[dict[str, object]] = []
    for index, section in enumerate(_sections(text), start=1):
        anchor = f"#{index:02d}"
        position = 0
        for number, line in section["body"]:
            body = _candidate(line)
            if body is None:
                continue
            position += 1
            claims.append({
                "id": f"{anchor}#c{position:02d}",
                "anchor": anchor,
                "text": body,
                "line": number,
                "digest": digest(body),
            })
        if position == 0:
            # 只有标题（或正文全在围栏里）：用标题本身作为该节唯一一条，保证
            # 锚点可被逐条判定或被原子节豁免，而不是从条款清单里消失。
            title = str(section["title"])
            claims.append({
                "id": f"{anchor}#c01",
                "anchor": anchor,
                "text": title,
                "line": section["line"],
                "digest": digest(title),
                "empty": True,
            })
    return claims
