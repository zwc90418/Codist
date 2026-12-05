FIX-UTF8 已完成，等待 astra 复审，未发起评审。

- `skills/codist-drawing/SKILL.md:105` 新增 3 行：明确无 BOM 的 UTF-8 写法、PowerShell 5.1 的替代方案，以及八问报错时先查编码。
- `tests/test_skills_inventory.py:139` 锁定 `UTF-8`、`BOM`、`Set-Content`，C12 不变。
- 三项验证退出码均为 `0`；65 项测试通过，独立复核为 168 行（上限 200），无 BOM、无内联契约。
- 报告：`dispatch/FIX-UTF8/report.md:1`；收据：`dispatch/FIX-UTF8/receipt.md:1`。未跑实验、未写 Git。