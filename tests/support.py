"""测试共用夹具：从设计文档里取样例 PRD。"""

from __future__ import annotations

import copy
import json
from pathlib import Path

from codist import prd
from codist.canonical import prd_digest

ROOT = Path(__file__).resolve().parents[1]
PRD_DOC = ROOT / "docs" / "PRD.draft.md"


def sample_block() -> dict:
    """取 ``docs/PRD.draft.md`` §4.2 的机器块（深拷贝，可随意改）。"""
    text = PRD_DOC.read_text(encoding="utf-8")
    block, findings = prd.parse_document(text)
    assert findings == [], findings
    assert block is not None
    return copy.deepcopy(block)


def sample_markdown(block: dict | None = None) -> str:
    """把机器块包成一份最小可校验的 PRD 文件内容。"""
    block = sample_block() if block is None else block
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# 样例\n\n正文只解释，不是契约。\n\n```codist-prd\n{body}\n```\n"


def signed_sample(at: str = "2026-10-20T00:00:00.000Z") -> dict:
    """样例 + 操作员确认 + 投影快照，可用于全量校验与注册。"""
    block = sample_block()
    block["confirmation"] = {
        "by": "operator",
        "at": at,
        "digest": prd_digest(block["requirements"], block["acceptance"]),
        "projection": {
            "requirements": copy.deepcopy(block["requirements"]),
            "acceptance": copy.deepcopy(block["acceptance"]),
        },
    }
    return block


def codes_of(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]
