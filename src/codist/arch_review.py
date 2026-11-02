"""ADR 五段、评审先验事实与棘轮（REQ-88）。"""

from __future__ import annotations

from typing import Any

from .arch_schema import finding

ADR_FIELDS = ("gap", "options", "decision", "owner", "revisit")


def check_adrs(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for index, adr in enumerate(block.get("adrs") or []):
        if not isinstance(adr, dict):
            findings.append(finding("E_ARCH_ADR", f"/adrs/{index}", "ADR 必须是对象"))
            continue
        for key in ADR_FIELDS:
            if not adr.get(key):
                findings.append(finding("E_ARCH_ADR", f"/adrs/{index}/{key}", f"ADR 缺 {key}"))
        revisit = adr.get("revisit")
        if isinstance(revisit, str) and revisit.strip() and not any(
                word in revisit for word in ("当", "若", "如果", "when", "if")):
            findings.append(finding("E_ARCH_ADR_REVISIT", f"/adrs/{index}/revisit",
                                    "revisit 必须可证伪（写清触发条件）"))
    return findings


def check_review(record: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if record.get("facts_checked") is not True:
        findings.append(finding("E_ARCH_REVIEW_FACTS", "/facts_checked", "评审必须先核对现状事实"))
    boundaries = record.get("boundaries") or []
    if not isinstance(boundaries, list) or not boundaries:
        findings.append(finding("E_ARCH_REVIEW_BOUNDARY", "/boundaries", "每个边界至少一个反例或明确无反对"))
    for index, item in enumerate(boundaries if isinstance(boundaries, list) else []):
        if not isinstance(item, dict) or not (item.get("counterexample") or item.get("no_objection_reason")):
            findings.append(finding("E_ARCH_REVIEW_BOUNDARY", f"/boundaries/{index}",
                                    "边界必须给反例或「无反对 + 理由」"))
    return findings


def check_ratchet(entries: list[dict[str, Any]], measured: dict[str, int],
                  current_rev: int) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for entry in entries:
        path = entry.get("path") if isinstance(entry, dict) else None
        lines = entry.get("lines") if isinstance(entry, dict) else None
        if not isinstance(path, str) or not isinstance(lines, int):
            findings.append(finding("E_ARCH_RATCHET", "/ratchet", "棘轮条目必须写 path 与 lines"))
            continue
        if path in measured and measured[path] > lines:
            findings.append(finding("E_ARCH_RATCHET_GROWTH", f"/ratchet/{path}",
                                    f"{path} 从 {lines} 增到 {measured[path]}；增长即拒"))
        due = entry.get("due")
        if isinstance(due, int) and due < current_rev and not entry.get("overdue_record"):
            findings.append(finding("E_ARCH_RATCHET_OVERDUE", f"/ratchet/{path}",
                                    f"到期 rev{due} 未拆且没有逾期记录"))
    return findings
