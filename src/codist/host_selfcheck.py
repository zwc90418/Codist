"""外部宿主只读自检（REQ-59）。"""

from __future__ import annotations

from typing import Mapping


def check(env: Mapping[str, str]) -> dict[str, object]:
    """只读当前环境；不打印值，只报 set/unset。"""
    required = ("DSH_HOME",)
    missing = [name for name in required if not env.get(name)]
    return {"ok": not missing, "missing": missing}
