"""ARCH 现状证据：文件/行引用必须真实（REQ-83）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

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
            if line is not None:
                if not isinstance(line, int) or isinstance(line, bool) or line < 1:
                    findings.append(finding("E_ARCH_EVIDENCE", f"/current_state/{index}/evidence/{offset}/line",
                                            "line 必须是正整数"))
                    continue
                if line > len(target.read_text(encoding="utf-8").splitlines()):
                    findings.append(finding("E_ARCH_EVIDENCE_LINE", f"/current_state/{index}/evidence/{offset}/line",
                                            f"行号越界：{path}:{line}"))
    return findings
