"""入口调用链只穿自己的 authority（REQ-58）。"""

from __future__ import annotations


def check(entrypoint: str, owner: str | None, *, resolution_by: str | None = None,
          allowed: bool | None = None) -> list[dict[str, str]]:
    if owner is None and not resolution_by:
        return [{"code": "E_ENTRY_NO_AUTHORITY", "path": entrypoint,
                 "message": "入口没有 authority，也没有 resolution_by"}]
    if allowed is False and not resolution_by:
        return [{"code": "E_ENTRY_CROSS_AUTHORITY", "path": entrypoint,
                 "message": "入口穿到了别人的 authority；补 resolution_by 或改调用"}]
    return []
