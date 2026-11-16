"""关闭本轮明确授权的 ARCH-REV19-P2-01；只改该条 status/summary，不删条目。"""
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
        "已修复（2026-11-17 补审裁决轮）：retro_debt_problems / legacy_debt_problems 现在把 "
        "review_debt.check 的全部 E_REVIEW_DEBT_SHAPE / E_REVIEW_DEBT_COVERAGE / "
        "E_REVIEW_DEBT_UNKNOWN / E_REVIEW_DEBT_UNCONSUMED 原样传给 closure，不再按 artifact "
        "形状或 items 是否为空过滤；顶层 /schema、artifact 缺失/null/非对象、rev 字符串、"
        "非空 items 的 COVERAGE 都会让 closure fail。证据：tests/test_review_debt_retro.py 的 "
        "null/missing/rev-string/空清单用例经 review_checks.gates 均 fail；"
        "py -m codist.review_debt check --root . exit 0（run/02-debt-check.out），"
        "定向测试 35 tests OK（run/07-targeted-tests.out）。"
    ),
}
print(review_debt.add_rows(".", [row]))
