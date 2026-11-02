"""ARCH 机器块：结构与标识校验（REQ-82/85 的最小实现）。

只做声明面：块在哪、必填键齐不齐、标识是否合法。语义（映射、证据、驱动）
由 ``arch_model`` / ``arch_evidence`` / ``arch_drivers`` 各自判。
"""

from __future__ import annotations

import json
import re
from typing import Any

SCHEMA = "codist/arch@1"
BLOCK = re.compile(r"```codist-arch\s*\n(.*?)\n```", re.S)
REQUIRED = ("schema", "arch_id", "revision", "title", "components", "layers", "modules", "drivers", "adrs")
ID = re.compile(r"ARCH-\d{4}")


def finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def parse(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    matches = BLOCK.findall(text)
    if not matches:
        return None, [finding("E_ARCH_BLOCK_MISSING", "/", "没有 codist-arch 机器块")]
    if len(matches) > 1:
        return None, [finding("E_ARCH_BLOCK_DUPLICATE", "/", "机器块只能有一个")]
    try:
        block = json.loads(matches[0])
    except json.JSONDecodeError as exc:
        return None, [finding("E_ARCH_BLOCK_JSON", "/", f"机器块不是合法 JSON：{exc.msg}")]
    if not isinstance(block, dict):
        return None, [finding("E_ARCH_BLOCK_JSON", "/", "机器块必须是对象")]
    return block, []


def validate(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for key in REQUIRED:
        if key not in block:
            findings.append(finding("E_ARCH_FIELD_MISSING", f"/{key}", f"缺少字段 {key}"))
    if block.get("schema") != SCHEMA:
        findings.append(finding("E_ARCH_SCHEMA", "/schema", f"schema 必须是 {SCHEMA}"))
    arch_id = block.get("arch_id")
    if not isinstance(arch_id, str) or not ID.fullmatch(arch_id):
        findings.append(finding("E_ARCH_ID", "/arch_id", "arch_id 必须是 ARCH-0001 形式"))
    revision = block.get("revision")
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        findings.append(finding("E_ARCH_REVISION", "/revision", "revision 必须是正整数"))
    for key in ("components", "layers", "modules", "drivers", "adrs"):
        if key in block and not isinstance(block[key], list):
            findings.append(finding("E_ARCH_TYPE", f"/{key}", f"{key} 必须是数组"))
    return findings
