"""从 Markdown 里切出 ``codist-prd`` 机器块。

只负责"找到块、转成 JSON 对象"；字段与语义检查在 ``prd_schema`` /
``prd_checks`` 里。解析失败一律返回 findings，不抛异常。
"""

from __future__ import annotations

import json
from typing import Any

from .codes import finding

FENCE_OPEN = "```codist-prd"
FENCE_CLOSE = "```"


def parse_document(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """返回 (机器块, 解析期 findings)；机器块为 None 表示无法继续。"""
    findings: list[dict[str, str]] = []
    if text.startswith("\ufeff"):
        findings.append(
            finding("E_DOC_BOM", "/", "文件以 BOM 开头；PRD 必须 UTF-8 无 BOM")
        )
        text = text.lstrip("\ufeff")

    blocks: list[str] = []
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        if lines[index].strip() != FENCE_OPEN:
            index += 1
            continue
        end = index + 1
        body: list[str] = []
        while end < len(lines) and lines[end].strip() != FENCE_CLOSE:
            body.append(lines[end])
            end += 1
        if end >= len(lines):
            findings.append(finding("E_BLOCK_MISSING", "/", "codist-prd 围栏没有闭合"))
            return None, findings
        blocks.append("\n".join(body))
        index = end + 1

    if not blocks:
        findings.append(finding("E_BLOCK_MISSING", "/", f"找不到 {FENCE_OPEN} 围栏"))
        return None, findings
    if len(blocks) > 1:
        findings.append(
            finding(
                "E_BLOCK_DUPLICATE",
                "/",
                f"发现 {len(blocks)} 个 codist-prd 围栏，只允许一个",
            )
        )
        return None, findings

    raw = blocks[0].strip()
    if not raw:
        findings.append(finding("E_BLOCK_MISSING", "/", "codist-prd 围栏内为空"))
        return None, findings
    try:
        block = json.loads(raw)
    except json.JSONDecodeError as exc:
        findings.append(
            finding(
                "E_BLOCK_NOT_JSON",
                "/",
                f"围栏内容不是合法 JSON：第 {exc.lineno} 行第 {exc.colno} 列 {exc.msg}",
            )
        )
        return None, findings
    if not isinstance(block, dict):
        findings.append(finding("E_TYPE_MISMATCH", "/", "机器块必须是 JSON 对象"))
        return None, findings
    return block, findings
