"""按督导指令追加一条“应另派”的 P2 债（只增，不删/不关既有条目）。"""
from __future__ import annotations

from codist import review_debt

row = {
    "id": "ARCH-REV19-P2-01",
    "severity": "p2",
    "status": "open",
    "owner": "supervisor",
    "due": "2026-12-31",
    "artifact": "dispatch/ARCH-REV19/report.md",
    "summary": (
        "补审形状过滤缺口（应另派）：review_debt.retro_debt_problems 只把「可认 artifact 条目」"
        "的 SHAPE 与「空 items」的 COVERAGE 传到 closure；顶层 /schema 错误、以及全为无 artifact "
        "的旧格式条目（owner/due 合法）产生的 SHAPE/COVERAGE 仍会被过滤，出现 CLI 拒绝而 closure "
        "放行的口径差。复现：items=[仅 owner/due 的旧格式条目] 或 schema 非 codist/review-debt@1 "
        "的文档，validate 有 SHAPE/COVERAGE，retro_debt_problems 返回空；review_checks.gates(...)"
        "[\"closure\"] 可能放行。与 ARCH rev19 补审记录本身无关，属既有收口链形状错误传播，"
        "按督导 2026-11-16T23:23 指令另派。"
    ),
}
print(review_debt.add_rows(".", [row]))
