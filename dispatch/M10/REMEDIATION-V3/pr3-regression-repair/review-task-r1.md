# PR #3 回归修复独立复审 r1

你是只读 reviewer。禁止修改仓库、禁止写 Git、禁止运行测试套件；可读文件、`git diff`、`git status` 与静态走查。只把复审正文写到指定输出文件。

## 复审对象

- 基线：`7b47672d2716c5dbdc1c7efa8d16d7e01ab04624`
- 改动：
  - `src/codist/activation.py`
  - `tests/test_worker_contract.py`
  - `tests/fixtures/worker/budget/cases.json`
- 派工与证据：`dispatch/M10/REMEDIATION-V3/pr3-regression-repair-prompt.md`、`dispatch/M10/REMEDIATION-V3/pr3-regression-repair/repair-draft.md`

## 必须回答

1. activation 锁前校验是否真的避免缺参/非法 `at` 创建 `ledger/`；锁内重复校验是否覆盖 TOCTOU；`LedgerBusy` 是否保留可重试类型；是否意外改变 DRW-0064 foundation 后的显式 `at` 语义。
2. 预算测试是否准确跟上操作员授权的 code=3600，同时保留 timeout 覆盖；有没有把生产缺陷改成测试绿。
3. Lifecycle c7 的冲突夹具隔离是否真隔离；正常 review/验收路径与严格冲突拒绝是否都保留；有没有削弱 `submit.py` 绑定。
4. 实际 diff 是否超出三个允许源码/测试文件；是否引入新的错误分类、时间语义、并发或兼容回归。
5. 证据文件是否足以支持结论；已知 base 既有失败仅为 `Activation.test_c5` 与 `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged`。

## 输出

首行 `conclusion: pass | fail`，然后按 P0/P1/P2/P3 列 findings；无 finding 明确写 `findings=[]`。每条给 `file:line`、可复现理由与最小修法。不要把“测试仍红”自动判成新回归，必须区分 base 既有失败。
