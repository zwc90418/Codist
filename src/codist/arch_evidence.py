"""ARCH 现状证据：文件/行引用必须真实（REQ-83）；``prd`` pin 必须对得上 registry。

``current_state`` 的证据只判“文件存在、行号不越界”，不判内容语义 —— 内容由评审读。
``@2`` 块额外读 ``prd/REGISTRY.json`` 核对 ``prd{id,rev,hash}``：登记存在、hash 相等、
且钉的是该 PRD 的最新已登记 rev。registry 读不了时 fail-closed，不静默跳过。
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Any

from . import arch_schema, prd_registry
from .arch_schema import finding


ARTIFACT_PATHS = frozenset({"prd/registry.json", "arch/registry.json", "drawings/registry.json",
                            "docs/plan.milestones.json", "ledger/head.json"})


def _evidence_kind(path: PurePosixPath) -> str | None:
    normalized = PurePosixPath(path.as_posix().casefold())
    if len(normalized.parts) > 1 and normalized.parts[0] == "src" and normalized.suffix == ".py":
        return "code"
    if len(normalized.parts) > 1 and normalized.parts[0] == "migrations":
        return "migration"
    name = normalized.as_posix()
    if name in {"pyproject.toml", "uv.lock", "poetry.lock"} or re.fullmatch(r"requirements[^/]*\.txt", name):
        return "dependency"
    if name in ARTIFACT_PATHS or re.fullmatch(r"prd/prd-0001\.rev[0-9]+\.json|arch/arch-0001\.rev[0-9]+\.md", name):
        return "artifact"
    return None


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
            rel = PurePosixPath(path.replace("\\", "/"))
            if block.get("schema") == arch_schema.SCHEMA:
                if (not rel.parts or rel.is_absolute() or ".." in rel.parts or ":" in rel.parts[0]
                        or not target.resolve().is_relative_to(base.resolve())):
                    findings.append(finding("E_ARCH_EVIDENCE_UNKNOWN", f"/current_state/{index}/evidence/{offset}",
                                            "证据必须位于仓库内"))
                    continue
                if item.get("kind") in ("plan", "docs"):
                    findings.append(finding("E_ARCH_PLAN_ONLY_CLAIM", f"/current_state/{index}/evidence/{offset}/kind",
                                            "计划或设计文档不是现状证据"))
                    continue
                kind = _evidence_kind(rel)
                if kind is None or kind != item.get("kind"):
                    findings.append(finding("E_ARCH_EVIDENCE_KIND", f"/current_state/{index}/evidence/{offset}/kind",
                                            "证据路径不符合声明的 kind"))
                    continue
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
            try:
                lines = target.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError):
                findings.append(finding("E_ARCH_EVIDENCE_UNKNOWN", f"/current_state/{index}/evidence/{offset}",
                                        f"无法读取 UTF-8 证据：{path}"))
                continue
            if line > len(lines):
                findings.append(finding("E_ARCH_EVIDENCE_LINE", f"/current_state/{index}/evidence/{offset}/line",
                                        f"行号越界：{path}:{line}"))
    findings.extend(check_prd_pin(block, base))
    return findings


def check_prd_pin(block: dict[str, Any], root: str | Path = ".") -> list[dict[str, str]]:
    """``@2`` 的 prd pin：registry 条目存在、hash 相等、是最新 rev。"""
    if block.get("schema") not in arch_schema.DECLARED_SCHEMAS:
        return []
    try:
        entries = prd_registry.load_registry(root)
    except (OSError, UnicodeDecodeError, RuntimeError) as exc:
        return [finding("E_ARCH_PRD_REGISTRY", "/prd", f"读不了 prd/REGISTRY.json：{exc}")]
    return arch_schema.check_prd(block, entries)
