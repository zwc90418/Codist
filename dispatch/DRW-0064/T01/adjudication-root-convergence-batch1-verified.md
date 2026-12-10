# DRW-0064/T01 Batch 1 督导验收裁决：中央写事务与 grant.revoke 纵向样例

> 时间：2026-12-10T04:40:00+08:00  
> 状态：Batch 1 完成；不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`

## 结论

Batch 1 attempt 25 完成 9 路径实施后，独立复核发现 R1–R3 三项行为缺陷；attempt 26 按补充裁决 2 完成第一次修复。督导与独立复审均确认 R1–R3 已真正修复，未发现 P0/P1/P2 或限定范围内回归。Batch 1 现标记完成，允许进入 Batch 2 的契约裁决；T01 仍未受理。

## 已复核事实

- R1：`evaluate_write_gate` 在调用计划谓词前深冻结可见行与隐藏后缀行；顶层/嵌套映射、列表、集合写入均 `TypeError`、零追加、账本可校验。
- R2：隐藏后缀分类先于可见重放；可见重复叠加隐藏同写/异义/双同写/相关冲突分别返回 `E_GRANT_DEFERRED` 或 `E_GRANT_CONFLICT`，无阻断时保持 `E_GRANT_REVOKED`，均零追加。
- R3：UUIDv7 时间派生自 `effective_at` 或显式解析 `at`；显式路径注入/全局读钟均 0，默认与 monotonic 路径注入读钟恰 1 次、全局读钟 0。
- 旧 exact/capability/cause_seq 引用、过期 CAS、双线程竞争、多事件续步、公共裸写拒却均保持。
- 督导独立复跑五套件 212/212、C-02–C-05 4/4、C-06 96/96、C-08 125/125；ARCH rev75/rev76 仅报告 seq 2157/2161 授权的 6 项未映射事实；棘轮、规则、diff check、账本全量校验通过。
- 22 份证据 SHA-256 全匹配；1,109 个受保护对象仅官方账本 HEAD/current 变化；seq 2165 前缀与修复前基线逐字节一致，后续仅官方 seq 2166–2169。
- 下游 73 项消费者回归与冻结基线同为 11 项既有失败，新增失败 0。
- 独立只读复审通过，未跑全量 discover、未改工作区、未写 Git。

## 证据

- 实施与修复收据：`dispatch/DRW-0064/T01/receipt.md` 第十六、十七节。
- 督导复核：`run/t01-supervisor-verify-batch1-20261210/summary.json`、`run/t01-supervisor-verify-batch1-repair1-20261210/summary.json`。
- R1–R3 独立复现：`run/t01-supervisor-verify-batch1-repair1-20261210/repair-verification.json`。
- 证据/保护快照核验：`run/t01-supervisor-verify-batch1-repair1-20261210/evidence-verification.json`。
- 消费者差分：`run/t01-supervisor-verify-batch1-repair1-20261210/consumer-differential.json`。

## 边界

- 实际修复只改 5 文件，未越出 Batch 1 预期 9 路径；`ledger_store.py 422/423`、`ledger_time_view.py 392/400`、`ledger_write_tx.py 354/400`、`grant.py 321/400`，`grant.py:136` 钉点不变。
- C-01 仍保持机器 `missing/open`；一次性 `operator-waived` 尚待最终验收精确绑定。
- ARCH 未映射事实与 seq 2157/2161 例外继续并存，未把红写绿。
- 未跑全量 discover、未请求正式 HostReview、未写 Git、未更新 PR #6、未启动 T02。

## 下一步

Batch 2 只读范围规划已完成，预计 22 个既有生产文件、0 个新模块。动码前需操作员确认是否批准 `docs/plan.milestones.rev<n>.json` 作为 milestones 不可变快照；确认前不派 Batch 2。
