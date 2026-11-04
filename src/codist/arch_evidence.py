"""ARCH 现状证据：文件/行引用必须真实（REQ-83）；``prd`` pin 必须对得上 registry。

``current_state`` 的证据只判“文件存在、行号不越界”，不判内容语义 —— 内容由评审读。
``@2`` 块额外读 ``prd/REGISTRY.json`` 核对 ``prd{id,rev,hash}``：登记存在、hash 相等、
且钉的是该 PRD 的最新已登记 rev。registry 读不了时 fail-closed，不静默跳过。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import arch_schema, prd_registry
from .arch_schema import finding


def check(block: dict[str, Any], root: str | Path = ".") -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    base = Path(root)
    for index, claim in enumerate(block.get("current_state") or []):
        if not isinstance(claim, dict):
            findings.append(finding("E_ARCH_CLAIM", f"/current_state/{index}", "现状断言必须是对象"))
            continue
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            findings.append(finding("E_ARCH_EVIDENCE_MISSING", f"/current_state/{index}/evidence",
                                    "现状断言必须带至少一条证据"))
            continue
        for offset, item in enumerate(evidence):
            path = item.get("path") if isinstance(item, dict) else None
            if not isinstance(path, str) or not path.strip():
                findings.append(finding("E_ARCH_EVIDENCE", f"/current_state/{index}/evidence/{offset}",
                                        "证据缺 path"))
                continue
            target = base / path
            if not target.is_file():
                findings.append(finding("E_ARCH_EVIDENCE_UNKNOWN", f"/current_state/{index}/evidence/{offset}",
                                        f"证据文件不存在：{path}"))
                continue
            line = item.get("line")
            if line is None:
                findings.append(finding("E_ARCH_EVIDENCE", f"/current_state/{index}/evidence/{offset}/line",
                                        "现状证据必须带 line（file+line）"))
                continue
            if not isinstance(line, int) or isinstance(line, bool) or line < 1:
                findings.append(finding("E_ARCH_EVIDENCE", f"/current_state/{index}/evidence/{offset}/line",
                                        "line 必须是正整数"))
                continue
            if line > len(target.read_text(encoding="utf-8").splitlines()):
                findings.append(finding("E_ARCH_EVIDENCE_LINE", f"/current_state/{index}/evidence/{offset}/line",
                                        f"行号越界：{path}:{line}"))
    findings.extend(check_prd_pin(block, base))
    return findings


def check_prd_pin(block: dict[str, Any], root: str | Path = ".") -> list[dict[str, str]]:
    """``@2`` 的 prd pin：registry 条目存在、hash 相等、是最新 rev。"""
    if block.get("schema") != arch_schema.SCHEMA:
        return []
    try:
        entries = prd_registry.load_registry(root)
    except (OSError, UnicodeDecodeError, RuntimeError) as exc:
        return [finding("E_ARCH_PRD_REGISTRY", "/prd", f"读不了 prd/REGISTRY.json：{exc}")]
    return arch_schema.check_prd(block, entries)
