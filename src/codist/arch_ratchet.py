"""规模债棘轮（REQ-88）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .arch_review import LINE_LIMIT, check_ratchet
from .arch_schema import finding

def check(entries: list[dict[str, Any]], measured: dict[str, int], current_rev: int):
    allowed = {row.get("path") for row in entries if isinstance(row, dict)
               and isinstance(row.get("path"), str)}
    return check_ratchet(entries, measured, current_rev) + [
        finding("E_ARCH_RATCHET_NEW", f"/ratchet/{path}", f"{path} 超过 {LINE_LIMIT} 行且不在基线")
        for path, lines in sorted(measured.items()) if lines > LINE_LIMIT and path not in allowed
    ]


def _valid_approval(approval: Any) -> bool:
    return (isinstance(approval, dict) and set(approval) == {"by", "at", "capability_ref", "lines"}
            and all(isinstance(approval[key], str) and approval[key].strip()
                    for key in ("by", "at", "capability_ref"))
            and type(approval["lines"]) is int and approval["lines"] > LINE_LIMIT)


def check_repository(root: Path, current_rev: int) -> list[dict[str, str]]:
    try:
        try:
            baseline = json.loads((root / "arch/ratchet.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            baseline = {}
        measured = {path.relative_to(root).as_posix(): len(path.read_text(encoding="utf-8").splitlines())
                    for path in sorted((root / "src/codist").glob("*.py")) if path.is_file()}
    except (OSError, ValueError) as exc:
        return [finding("E_ARCH_RATCHET", "/ratchet", f"无法读取基线或源码：{exc}")]
    if not isinstance(baseline, dict):
        return [finding("E_ARCH_RATCHET", "/ratchet", "基线必须按 path 索引")]
    entries = []
    findings = []
    for path, row in sorted(baseline.items()):
        if (not isinstance(row, dict) or set(row) not in ({"owner", "due", "lines"},
                                                          {"owner", "due", "lines", "approval"})
                or not isinstance(row["owner"], str) or not row["owner"].strip()
                or type(row["due"]) is not int or row["due"] < 1
                or type(row["lines"]) is not int or row["lines"] <= LINE_LIMIT):
            findings.append(finding("E_ARCH_RATCHET", f"/ratchet/{path}", "基线需要 owner、到期修订与超限行数"))
        elif measured.get(path, 0) > LINE_LIMIT:
            entry = {"path": path, **row}
            if "approval" in entry and not _valid_approval(entry["approval"]):
                entry.pop("approval")
                if measured[path] <= row["lines"]:
                    findings.append(finding("E_ARCH_RATCHET", f"/ratchet/{path}/approval", "增长审批不完整"))
            entries.append(entry)
    return findings + check(entries, measured, current_rev)
