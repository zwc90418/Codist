"""规模债棘轮（REQ-88）。"""

from __future__ import annotations

from typing import Any

from .arch_review import check_ratchet


def check(entries: list[dict[str, Any]], measured: dict[str, int], current_rev: int):
    return check_ratchet(entries, measured, current_rev)
