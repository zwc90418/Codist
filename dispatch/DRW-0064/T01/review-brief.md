# DRW-0064/T01 审查简报

> 本文件只索引权威材料，不替代图纸、PRD、ARCH、裁决或正式报告，也不指示 reviewer 忽略任何 finding。

## 当前授权与方案

- 操作员签批：`dispatch/M10/operator-authorizations.md` 的 2026-12-10T02:34:56+08:00 节。
- 三方最优方案：`dispatch/M10/root-convergence-final-plan.md`。
- 当前批次：Batch 2 注册、授权与快照，裁决见 `dispatch/DRW-0064/T01/adjudication-root-convergence-batch2.md`；操作员已批准 `docs/plan.milestones.rev<n>.json` 为 milestones 事件前不可变快照。
- Batch 1 中央写事务与 `grant.revoke` 纵向样例已完成并通过督导/独立复审，见 `dispatch/DRW-0064/T01/adjudication-root-convergence-batch1-verified.md`；R1–R3 不得回归。
- Batch 0 已完成并提交 `5ff0f4dca059f356f676c9c953148b04ad3d0aca`：仅大型 baseline diff 链接化，真实 prompt 6,342 字符；完整 context、evaluate、sources 与报告绑定不变。
- Batch 1 ARCH 一次性例外：`operator.override` seq 2157 与补充 seq 2161，仅允许 `src/codist/ledger_write_tx.py` 临时未映射及其精确未归层导入事实；真实越层、时钟、棘轮与行为门不豁免。`arch check` 仍须如实显示未映射/planned，owner=supervisor，due=before M10C closure。
- Batch 1 补充裁决 1：`dispatch/DRW-0064/T01/adjudication-root-convergence-batch1-addendum1.md`，将预期写集扩为 9 路径，迁移 3 处 REQ-210 倒序旧断言与 5 处历史 fixture，并明确 `E_GRANT_DEFERRED` / `E_GRANT_CONFLICT`。
- Batch 1 补充裁决 2：`dispatch/DRW-0064/T01/adjudication-root-convergence-batch1-addendum2.md`。独立复核已证实 R1 隐藏物理行可被计划谓词篡改并写出损坏账本（P1）、R2 可见重放掩盖隐藏冲突/双隐藏同写（P2）、R3 显式历史 at 仍读全局墙钟（P2）；本次只修这三项，写集仍为 9 路径。
- Batch 2 首次实施独立复审：`dispatch/DRW-0064/T01/batch2-independent-review.md`，结论 fail（P0=1/P1=8/P2=2）；督导另复现 drawing 非目标快照缺失未 fail-closed、amend OWNERS 重放不补、amend 快照锁内写。合并裁决见 `dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair1.md`，当前只进行第一次修复，未受理 T01。

## 累计审查基线与旧发现

- 累计基线：T01 前提交 `2246982d25847e6772893d561e75bcba52f85963`。
- 上一份正式 HostReview：`reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json`，结论 fail，P0=0/P1=2/P2=3/P3=1。
- 三方调查：`dispatch/M10/investigation-t01-root-convergence-carbon-high.md`、`dispatch/M10/root-convergence-supervisor-review.md`、`dispatch/M10/root-convergence-astra-review.md`。

## 证据阅读方式

- 大型 baseline 的完整 diff 位于 `dispatch/DRW-0064/T01/task.diff`；prompt 中的 path、SHA-256 与 bytes_len 绑定其原始字节。
- 机器评测仍消费完整 diff 与 `ReviewLenses.context`；链接化只改变模型文本载荷，不改变报告 materials、sources、覆盖或 finding 判据。
- C-01 历史红证仍缺；操作员已批准一次性 `operator-waived` 验收例外，但机器事实必须继续保持 `missing/open`，不得写成 `verified`。
