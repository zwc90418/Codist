"""需求讨论的条款切分：列表项、表格行、规范性句子（REQ-76）。"""

from __future__ import annotations

import hashlib
import re

SECTION = re.compile(r"^##\s+(.+?)\s*$")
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


def split(text: str) -> list[dict[str, object]]:
    """返回条款列表：``id`` 为 ``<节序号>#c<序号>``，同一输入逐字节稳定。"""
    claims: list[dict[str, object]] = []
    section = 0
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = SECTION.match(line)
        if heading:
            section += 1
            continue
        if section == 0:
            continue
        body = _candidate(line)
        if body is None:
            continue
        claims.append({
            "id": f"#{section:02d}#c{len(claims) + 1:02d}",
            "anchor": f"#{section:02d}",
            "text": body,
            "line": number,
            "digest": digest(body),
        })
    return claims
