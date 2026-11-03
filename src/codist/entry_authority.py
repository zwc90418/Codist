"""入口调用链只穿自己的 authority（REQ-58）。

最小可判形态：从 ``entrypoint:<id>`` 沿 wiring 的 ``from → to`` 走到头，链上出现的
每个符号（``模块#符号``）都必须由入口的 ``created_by`` 拥有；确需双属主时，在入口上
声明 ``resolution_by``（解析归 A、行为归 B），该任务拥有的符号才被放行。缺省只按
``created_by`` 推，不猜。

纯函数：不读文件、不碰账本；调用方把 wiring 与 ``authority_of`` 属主表传进来。
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

CODE = "E_ENTRY_CROSS_AUTHORITY"


def chain(entry_id: str, wiring: Iterable[dict[str, Any]]) -> list[str]:
    """入口可达的全部符号，按首次触达顺序；不含 ``entrypoint:`` 节点与环。"""
    start = f"entrypoint:{entry_id}"
    edges: dict[str, list[str]] = {}
    for edge in wiring:
        if not isinstance(edge, dict):
            continue
        source, target = edge.get("from"), edge.get("to")
        if isinstance(source, str) and isinstance(target, str):
            edges.setdefault(source, []).append(target)
    seen = {start}
    result: list[str] = []
    pending = [start]
    while pending:
        node = pending.pop(0)
        for neighbour in edges.get(node, []):
            if neighbour in seen:
                continue
            seen.add(neighbour)
            if not neighbour.startswith("entrypoint:"):
                result.append(neighbour)
            pending.append(neighbour)
    return result


def check(
    entry_id: str,
    created_by: Any,
    symbols: Iterable[str],
    owners: Mapping[str, str],
    path: str,
    *,
    resolution_by: Any = None,
) -> list[dict[str, str]]:
    """链上出现别的任务的 authority 符号即拒；``resolution_by`` 声明的属主放行。"""
    if not isinstance(created_by, str) or not created_by.strip():
        return []
    allowed = {created_by}
    if isinstance(resolution_by, str) and resolution_by.strip():
        allowed.add(resolution_by)
    findings: list[dict[str, str]] = []
    for symbol in symbols:
        owner = owners.get(symbol)
        if owner is None or owner in allowed:
            continue
        findings.append({
            "code": CODE,
            "path": path,
            "message": (
                f"入口 {entry_id} 的调用链穿过 {symbol}，该符号属主是 {owner}；"
                f"允许的属主只有 {' / '.join(sorted(allowed))}（created_by"
                f"{' / resolution_by' if len(allowed) > 1 else ''}）。"
                "要么改调用，要么在入口上声明 resolution_by"
            ),
        })
    return findings
