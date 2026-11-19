"""从工程目录装载施工进度所需的事实与编辑判断。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import ledger_store
from .plan_model import fold

PRD_PATTERN = re.compile(r"```codist-prd\s*\n(.*?)\n```", re.S)
DRAWING_PATTERN = re.compile(r"```codist-drawing\s*\n(.*?)\n```", re.S)


def read_milestone_json(root: str | Path = ".") -> Any:
    return json.loads((Path(root) / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))


def first_claim_prd(root: str | Path = ".") -> dict[str, Any] | None:
    from .prd_parse import parse_document

    directory = Path(root) / "prd"
    for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        try:
            block, findings = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if block is not None and not findings:
            return block
    return None


def _machine_block(path: Path, pattern: re.Pattern[str]) -> dict[str, Any] | None:
    match = pattern.search(path.read_text(encoding="utf-8"))
    if match is None:
        return None
    block = json.loads(match.group(1))
    return block if isinstance(block, dict) else None


def load_prd(root: Path) -> dict[str, Any]:
    for path in sorted((root / "prd").glob("*.md")):
        block = _machine_block(path, PRD_PATTERN)
        if block is not None:
            return block
    raise ValueError("prd/ 下没有带 codist-prd 机器块的文件")


def load_drawings(root: Path) -> list[dict[str, Any]]:
    blocks = []
    for path in sorted((root / "drawings").glob("*.md")):
        block = _machine_block(path, DRAWING_PATTERN)
        if block is not None:
            blocks.append(block)
    return blocks


def load_events(root: Path) -> list[dict[str, Any]]:
    return ledger_store.events(root)


def load_editorial(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    docs = root / "docs"
    milestones = json.loads((docs / "plan.milestones.json").read_text(encoding="utf-8"))
    gaps_path = docs / "plan.gaps.json"
    gaps = json.loads(gaps_path.read_text(encoding="utf-8")) if gaps_path.exists() else {}
    return milestones, gaps


def derive(root: Path) -> dict[str, Any]:
    prd, drawings = load_prd(root), load_drawings(root)
    return fold(load_events(root), prd, drawings, load_editorial(root))
