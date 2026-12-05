"""检查器上下文：只给事件、registry、上一版产物与人工记录，不含 root（REQ-85）。"""

from __future__ import annotations

from typing import Any


def build(*, events: list[dict[str, Any]] | None = None,
          registry: dict[str, Any] | None = None,
          previous: dict[str, Any] | None = None,
          manual: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "events": list(events or []),
        "registry": dict(registry or {}),
        "previous": dict(previous or {}),
        "manual": list(manual or []),
        "root": None,
    }
