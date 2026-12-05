"""从 Markdown 里切出 ``codist-drawing`` 机器块。

只负责“找到块、转成 JSON 对象”；字段与语义检查在 ``drawing_schema`` /
``drawing_checks`` 里。解析失败一律返回 findings，不抛异常。
"""

from __future__ import annotations

import json
from typing import Any

from .drawing_codes import drawing_finding

FENCE_OPEN = "```codist-drawing"
FENCE_CLOSE = "```"


def split_machine_body(raw: bytes) -> tuple[bytes, bytes]:
    """Return the exact prefix and suffix, including the fences, of a parsed drawing."""
    lines = raw.decode("utf-8").splitlines(keepends=True)
    start = next(index for index, line in enumerate(lines) if line.strip() == FENCE_OPEN)
    end = next(index for index in range(start + 1, len(lines)) if lines[index].strip() == FENCE_CLOSE)
    return "".join(lines[:start + 1]).encode("utf-8"), "".join(lines[end:]).encode("utf-8")


def _collect_blocks(lines: list[str]) -> list[str] | None:
    """收集全部围栏内容；``None`` 表示有围栏没有闭合。"""
    blocks: list[str] = []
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
            return None
        blocks.append("\n".join(body))
        index = end + 1
    return blocks


def parse_document(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """返回 (机器块, 解析期 findings)；机器块为 None 表示无法继续。"""
    findings: list[dict[str, str]] = []
    if text.startswith("\ufeff"):
        findings.append(
            drawing_finding("E_DOC_BOM", "/", "文件以 BOM 开头；图纸必须 UTF-8 无 BOM")
        )
        text = text.lstrip("\ufeff")

    blocks = _collect_blocks(text.splitlines())
    if blocks is None:
        findings.append(
            drawing_finding("E_BLOCK_MISSING", "/", "codist-drawing 围栏没有闭合")
        )
        return None, findings
    if not blocks:
        findings.append(
            drawing_finding("E_BLOCK_MISSING", "/", f"找不到 {FENCE_OPEN} 围栏")
        )
        return None, findings
    if len(blocks) > 1:
        findings.append(
            drawing_finding(
                "E_BLOCK_DUPLICATE",
                "/",
                f"发现 {len(blocks)} 个 codist-drawing 围栏，只允许一个",
            )
        )
        return None, findings

    raw = blocks[0].strip()
    if not raw:
        findings.append(drawing_finding("E_BLOCK_MISSING", "/", "codist-drawing 围栏内为空"))
        return None, findings
    try:
        block = json.loads(raw)
    except json.JSONDecodeError as exc:
        findings.append(
            drawing_finding(
                "E_BLOCK_NOT_JSON",
                "/",
                f"围栏内容不是合法 JSON：第 {exc.lineno} 行第 {exc.colno} 列 {exc.msg}",
            )
        )
        return None, findings
    if not isinstance(block, dict):
        findings.append(drawing_finding("E_TYPE_MISMATCH", "/", "机器块必须是 JSON 对象"))
        return None, findings
    return block, findings


def parse_document_bytes(raw: bytes) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """按 UTF-8 解码图纸字节，并沿用文本解析的返回契约。"""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, [drawing_finding("E_BLOCK_NOT_JSON", "/", "文件不是合法 UTF-8，无法解析机器块")]
    return parse_document(text)
