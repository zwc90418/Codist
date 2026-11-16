"""直接更新已关闭条目的 summary（add_rows 不会改写已清条目）。"""
from __future__ import annotations

import json

from codist import review_debt

path = review_debt.p2_path(".")
document = json.loads(path.read_text(encoding="utf-8"))
summary = (
    "已修复（2026-11-17 补审裁决轮）：retro_debt_problems / legacy_debt_problems 把 "
    "review_debt.check 的全部 E_REVIEW_DEBT_SHAPE / E_REVIEW_DEBT_COVERAGE / "
    "E_REVIEW_DEBT_UNKNOWN / E_REVIEW_DEBT_UNCONSUMED 原样传给 closure，不再按 artifact "
    "形状或 items 是否为空过滤；顶层 /schema、artifact 缺失/null/非对象、rev 字符串、"
    "非空 items 的 COVERAGE 都有经 review_checks.gates 断言为 fail 的负例。裸 owner/due "
    "占位表保留既有兼容（仅该形态跳过补审传播，owner/due 校验仍跑）。证据："
    "tests/test_review_debt_retro.py 28 tests OK（run/03-retro-tests.out），"
    "定向 tests.test_review_debt + tests.test_review_debt_retro 39 tests OK"
    "（run/07-targeted-tests.out），review_debt check exit 0（run/02-debt-check.out）。"
)
for item in document["items"]:
    if item.get("id") == "ARCH-REV19-P2-01":
        item["summary"] = summary
        break
problems = review_debt.validate_p2(document)
if problems:
    raise SystemExit(problems)
review_debt._write_p2(".", document)
print("updated")
