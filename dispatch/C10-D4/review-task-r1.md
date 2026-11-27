# C10-D4 只读评审（r1）

仓库根 `F:\codist`。这是对 `D-C8-NAIVE-CLOCK-STR` 修复的独立评审。**只读**：不要改文件、不跑全量套件、不写 Git。

## 改动范围（只允许这两处）

- `src/codist/closure.py`：新增 `_verdict_day`；`check`/`confirm` 在 `_review_debt_gate`
  之前校验 `now`，naive/空/非法 → `ValueError`；日期改用 `arch_impact.verdict_day(now, None)`；
  docstring 与 `--now` help 同步；`datetime` import 清理。
- `tests/test_closure_clock.py`（新增）：6 项测试。

请用 `git diff src/codist/closure.py` 与直接读新测试文件核对；任务合同见
`dispatch/C10-D4/prompt.md`，收据见 `dispatch/C10-D4/run/`（其中 `05-cli-aware.out`
是 worker 沙箱受限的记录，督导外层复跑为退 2）。

## 要挑的问题（逐条给结论 + 证据）

1. **边界位置**：把校验放在 `_review_debt_gate` 之前是否正确？有没有路径能在校验前使用 naive
   （例如 `run_cases`、`main`、其它内部调用方）？如果有，说明影响。
2. **错误分类**：`ValueError` 是否合适（R6：输入错误 vs 业务拒绝 vs 系统故障）？CLI 已退 3，
   库边界抛 `ValueError` 是否有调用方会把它误当“内部错误”？给出 grep 证据。
3. **语义**：`verdict_day(now, None)` 是否真的等价于“带时区的本地日历日”，没有引入 UTC/本地漂移？
   空串/空白串的拒绝是否过严或过松？
4. **测试强度**：`tests/test_closure_clock.py` 是否真的证明“naive 不落账本”？
   有没有断言被弱化（例如只 mock 门、不验证真实账本）？有没有漏掉 `confirm` 的失败路径？
   注意 `test_check_rejects_naive_clock_before_gate_without_writing` 用 patch 证明门没被调用，
   请判断这个 mock 是否让“不落账本”的证明变弱。
5. **既有契约**：`tests/test_audit_impact_grant_gate.py` 的 naive 用例走 `milestones.main`，
   本轮是否确实不影响它？`tests/test_closure_idempotent.py` / `test_closure_isolation.py`
   是否仍覆盖原语义？
6. **文档一致性**：`--now` 的 help 与 docstring 是否与实际行为一致；`run_cases` 未改是否需要
   在 docstring 里说明？
7. **回归风险**：有没有测试或调用方依赖“naive 被当本地时间”的旧行为？给出 grep 证据。

## 结论格式

只输出：
- `P0/P1/P2` 列表（每条：文件:行、问题、为什么是问题、建议修法）；或
- `REVIEW: pass`。
最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
