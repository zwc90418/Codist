"""入口调用链只穿自己的 authority（REQ-58）；``@5`` 起按有序多跳链核（REQ-90）。

最小可判形态：从 ``entrypoint:<id>`` 沿 wiring 的 ``from → to`` 走到头，链上出现的
每个符号（``模块#符号``）都必须由入口的 ``created_by`` 拥有；确需双属主时，在入口上
声明 ``resolution_by``（解析归 A、行为归 B），该任务拥有的符号才被放行。缺省只按
``created_by`` 推，不猜。

``@5`` 把 ``resolution_by`` 换成**有序数组**：第 i 项必须是链上第 i 个外部属主
（首次触达顺序、去重、去掉 ``created_by``）。顺序不符、漏跳、多跳、重复、未知任务、
超过 ``MAX_RESOLUTION_HOPS``、链上成环都拒绝；不自动补跳、不按集合放行。

纯函数：不读文件、不碰账本；调用方把 wiring 与 ``authority_of`` 属主表传进来。
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

#: 子命令 → 承载模块。这里只登记模块名，参数语义归各模块自己。
FORWARD = {
    "next": ("codist.next", "只读阶段判定与阶段预检"),
    "prd": ("codist.prd", "PRD 校验、注册与确认"),
    "claims": ("codist.claims", "条款覆盖门与增量合并"),
    "impact": ("codist.impact", "影响面状态、diff 与 PRD 候选"),
    "drawing": ("codist.drawing", "图纸校验、amend 与收口"),
    "arch": ("codist.arch", "ARCH 校验与注册"),
    "milestones": ("codist.milestones", "里程碑划分、校验与确认"),
    "plan": ("codist.plan", "进度报告生成与校验"),
    "ledger": ("codist.ledger", "账本自检与切段"),
    "sources": ("codist.sources", "需求讨论覆盖门"),
    "prd_revision": ("codist.prd_revision", "PRD 升版影响面扫描"),
    "review_debt": ("codist.review_debt", "评审债务清单"),
    "review": ("codist.review", "评审唯一入口（run/check/status/request/tick/argue/waive）"),
    "findings": ("codist.findings", "P0–P3 评审债清单"),
    "portability": ("codist.portability", "可移植性检查"),
    "doctor": ("codist.doctor", "环境自检"),
}

CODE = "E_ENTRY_CROSS_AUTHORITY"
ORDER_CODE = "E_RESOLUTION_ORDER"
CHAIN_CODE = "E_RESOLUTION_CHAIN"
#: ``@5`` 的多跳上限：外部属主（不含 ``created_by``）最多 8 个。超限即拒，不截断。
MAX_RESOLUTION_HOPS = 8


def _edges(wiring: Iterable[dict[str, Any]]) -> dict[str, list[str]]:
    edges: dict[str, list[str]] = {}
    for edge in wiring:
        if not isinstance(edge, dict):
            continue
        source, target = edge.get("from"), edge.get("to")
        if isinstance(source, str) and isinstance(target, str):
            edges.setdefault(source, []).append(target)
    return edges


def analyze(entry_id: str, wiring: Iterable[dict[str, Any]]) -> tuple[list[str], bool]:
    """入口可达符号（首次触达顺序）与“可达子图是否成环”。

    环的判定在可达子图上做（含 ``entrypoint:`` 节点）：只要从入口走得到一条回边，
    整条链就不可信，调用方必须拒绝。``chain`` 保留兼容面：只看符号顺序，不报环。
    """
    edges = _edges(wiring)
    start = f"entrypoint:{entry_id}"
    seen = {start}
    symbols: list[str] = []
    order: list[str] = []
    pending = [start]
    while pending:
        node = pending.pop(0)
        order.append(node)
        for neighbour in edges.get(node, []):
            if neighbour in seen:
                continue
            seen.add(neighbour)
            if not neighbour.startswith("entrypoint:"):
                symbols.append(neighbour)
            pending.append(neighbour)

    # 迭代 DFS 判环：0 未访问 / 1 在栈上 / 2 已完成。
    reachable = set(order)
    color: dict[str, int] = {}
    for root in order:
        if color.get(root, 0) != 0:
            continue
        stack: list[tuple[str, int]] = [(root, 0)]
        color[root] = 1
        while stack:
            node, index = stack[-1]
            neighbours = [item for item in edges.get(node, []) if item in reachable]
            if index < len(neighbours):
                stack[-1] = (node, index + 1)
                neighbour = neighbours[index]
                state = color.get(neighbour, 0)
                if state == 1:
                    return symbols, True
                if state == 0:
                    color[neighbour] = 1
                    stack.append((neighbour, 0))
            else:
                color[node] = 2
                stack.pop()
    return symbols, False


def chain(entry_id: str, wiring: Iterable[dict[str, Any]]) -> list[str]:
    """入口可达的全部符号，按首次触达顺序；不含 ``entrypoint:`` 节点与环。"""
    symbols, _cycle = analyze(entry_id, wiring)
    return symbols


def ordered_owners(
    symbols: Iterable[str],
    owners: Mapping[str, str],
    created_by: Any,
) -> list[str]:
    """链上外部属主的有序序列：首次触达、去重、去掉 ``created_by``。"""
    sequence: list[str] = []
    for symbol in symbols:
        owner = owners.get(symbol)
        if owner is None or owner == created_by or owner in sequence:
            continue
        sequence.append(owner)
    return sequence


def _allowed(created_by: Any, resolution_by: Any) -> set[str]:
    allowed = {created_by}
    if isinstance(resolution_by, str) and resolution_by.strip():
        allowed.add(resolution_by.strip())
    elif isinstance(resolution_by, (list, tuple)):
        for item in resolution_by:
            if isinstance(item, str) and item.strip():
                allowed.add(item.strip())
    return allowed


def check(
    entry_id: str,
    created_by: Any,
    symbols: Iterable[str],
    owners: Mapping[str, str],
    path: str,
    *,
    resolution_by: Any = None,
) -> list[dict[str, str]]:
    """链上出现别的任务的 authority 符号即拒；``resolution_by`` 声明的属主放行。

    ``resolution_by`` 接受单字符串（``@1–@4`` 的双属主）或字符串数组（``@5`` 的
    有序链）；本函数只看“允许哪些属主”，顺序与逐跳覆盖由 :func:`check_ordered` 判。
    """
    if not isinstance(created_by, str) or not created_by.strip():
        return []
    allowed = _allowed(created_by, resolution_by)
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


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def check_ordered(
    entry_id: str,
    created_by: Any,
    resolution_by: Any,
    wiring: Iterable[dict[str, Any]],
    owners: Mapping[str, str],
    tasks: Iterable[str],
    path: str,
) -> list[dict[str, str]]:
    """``@5`` 的有序多跳链判定；``resolution_by`` 必须与链上首次触达顺序逐项相等。

    顺序：先报“链上有人没被声明”（沿用 ``E_ENTRY_CROSS_AUTHORITY``，与 ``@4``
    同码同文案），再做链/形状判定（重复、未知任务、自跳、超上限、成环），最后才判
    顺序与凑数（``E_RESOLUTION_ORDER``）。先覆盖再排序，避免缺跳时叠两条码。
    """
    symbols, cycle = analyze(entry_id, wiring)
    if cycle:
        return [
            _finding(
                CHAIN_CODE,
                path,
                f"入口 {entry_id} 的可达链成环；先断开回边，再声明有序 resolution_by",
            )
        ]
    if resolution_by is None:
        resolution_by = []
    if isinstance(resolution_by, str):
        # 单跳保留 ``@4`` 的字符串写法；多跳必须写成数组，顺序才可判。
        resolution_by = [resolution_by] if resolution_by.strip() else []
    if not isinstance(resolution_by, list):
        # 形状错由 drawing_schema 的版本门报（@5 要求数组或单跳字符串）；这里不重复。
        return []
    declared = [item.strip() for item in resolution_by if isinstance(item, str)]
    gap = check(entry_id, created_by, symbols, owners, path, resolution_by=declared)
    if gap:
        return gap

    known = set(tasks)
    if any(not isinstance(item, str) or not item.strip() for item in resolution_by):
        return [_finding(CHAIN_CODE, path, "resolution_by 的每一项都必须是非空字符串")]
    duplicate = sorted({item for item in declared if declared.count(item) > 1})
    if duplicate:
        return [
            _finding(
                CHAIN_CODE,
                path,
                f"resolution_by 有重复跳：{' / '.join(duplicate)}；每个属主只写一次",
            )
        ]
    if isinstance(created_by, str) and created_by in declared:
        return [
            _finding(
                CHAIN_CODE,
                path,
                f"resolution_by 写了 created_by（{created_by}）；解析链只列外部属主",
            )
        ]
    unknown = sorted(set(declared) - known)
    if unknown:
        return [
            _finding(
                CHAIN_CODE,
                path,
                f"resolution_by 里有本图不存在的 task_id：{' / '.join(unknown)}",
            )
        ]
    expected = ordered_owners(symbols, owners, created_by)
    if len(declared) > MAX_RESOLUTION_HOPS or len(expected) > MAX_RESOLUTION_HOPS:
        return [
            _finding(
                CHAIN_CODE,
                path,
                f"多跳解析链最多 {MAX_RESOLUTION_HOPS} 跳，实际声明 {len(declared)} 跳、"
                f"链上有 {len(expected)} 个外部属主；先拆入口或改调用",
            )
        ]
    if set(declared) != set(expected):
        missing = [owner for owner in expected if owner not in declared]
        extra = [owner for owner in declared if owner not in expected]
        pieces: list[str] = []
        if missing:
            pieces.append(f"漏了 {' / '.join(missing)}")
        if extra:
            pieces.append(f"多了 {' / '.join(extra)}（链上没有它认领的符号）")
        return [
            _finding(
                ORDER_CODE,
                path,
                f"入口 {entry_id} 的 resolution_by 与链上属主不匹配：{'；'.join(pieces)}；"
                f"期望顺序是 {' → '.join(expected) or '（空）'}",
            )
        ]
    if declared != expected:
        return [
            _finding(
                ORDER_CODE,
                path,
                f"入口 {entry_id} 的 resolution_by 顺序与链上首次触达顺序不一致："
                f"声明 {' → '.join(declared)}，期望 {' → '.join(expected)}",
            )
        ]
    return []
