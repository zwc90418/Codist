"""更新已关闭的 ARCH-REV19-P2-01 summary（按真实测试计数与证据）。"""
from __future__ import annotations

from codist import review_debt

row = {
    "id": "ARCH-REV19-P2-01",
    "severity": "p2",
    "status": "closed",
    "owner": "supervisor",
    "due": "2026-12-31",
    "artifact": "dispatch/ARCH-REV19/report.md",
    "summary": (
        "已修复（2026-11-17 补审裁决轮）：retro_debt_problems / legacy_debt_problems 把 "
        "review_debt.check 的全部 E_REVIEW_DEBT_SHAPE / E_REVIEW_DEBT_COVERAGE / "
        "E_REVIEW_DEBT_UNKNOWN / E_REVIEW_DEBT_UNCONSUMED 原样传给 closure，不再按 artifact "
        "形状或 items 是否为空过滤；顶层 /schema、artifact 缺失/null/非对象、rev 字符串、"
        "非空 items 的 COVERAGE 都有经 review_checks.gates 断言为 fail 的负例。裸 owner/due "
        "占位表保留既有兼容（仅该形态跳过补审传播，owner/due 校验仍跑）。证据："
        "tests/test_review_debt_retro.py 28 tests OK（run/03-retro-tests.out），"
        "定向 tests.test_review_debt + tests.test_review_debt_retro 39 tests OK"
        "（run/07-targeted-tests.out），review_debt check exit 0（run/02-debt-check.out）。"
    ),
}
print(review_debt.add_rows(".", [row]))
