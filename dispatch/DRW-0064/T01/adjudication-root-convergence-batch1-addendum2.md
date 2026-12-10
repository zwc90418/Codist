# DRW-0064/T01 Batch 1 补充裁决 2：独立复核发现的三项行为缺陷

> 时间：2026-12-10T04:02:41+08:00  
> 状态：批准 Batch 1 第一次修复轮；不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`

## 结论与分类

Batch 1 attempt 25 已完成 9 路径实施并申报完成。督导独立复跑 207 项目标测试、C-02–C-05/C-06/C-08、ARCH rev75/rev76、棘轮、规则、diff check、账本全量校验及 20 份证据哈希，均符合原裁决；随后独立只读代码复核发现 **P1×1、P2×2**。督导已用隔离临时账本逐项复现，三项全部成立：

| 编号 | 严重度 | 已复现事实 |
|---|---|---|
| R1 | P1 | 隐藏后缀原始可变行传入计划谓词；谓词把隐藏屏障 `seq` 改为 999 后，中央事务仍提交 `seq=1000`，`Ledger.verify()` 报 `E_SEGMENT_TAMPERED`。 |
| R2 | P2 | 已有可见同键撤销时，隐藏同键异义或两个隐藏同写被可见重放短路掩盖；服务返回 `E_GRANT_REVOKED` 而非 `E_GRANT_CONFLICT`，虽零追加但违反冲突优先。 |
| R3 | P2 | 奠基前显式历史 `at` 的撤销仍由 `_commit_raw → uuid7()` 读取全局 `clock.now_ms()`；注入时钟之外多读一次墙钟。 |

复现脚本与结果：`run/t01-supervisor-verify-batch1-20261210/reproduce_review_findings.py`、`review-findings-reproduction.json`。这是 Batch 1 实施后的第一次修复轮，不是“两次修复不收敛”；不启动独立调查，不退回或丢弃 attempt 25 已产生的工作树事实。

## 1. 修复 R1：计划谓词只接收深只读快照

- `evaluate_write_gate` 对可见行与隐藏后缀行调用 `key_match`、`semantic_match`、`relevant` 前，必须先把每行转为深只读快照。
- 快照至少冻结映射、列表/元组、集合；业务谓词对可见或隐藏行任何层级的写入尝试必须抛 `TypeError`。
- 谓词不得取得 `_write_history()` 返回的可变原始行；中央门禁不得允许计划谓词通过共享引用篡改物理历史。
- 增加正反例：可见行与隐藏行分别尝试改顶层字段和嵌套字段；均零追加、账本仍可 `verify()`。
- 保持现有纯域矩阵、grant 纵向样例与旧链回放行为不变。

## 2. 修复 R2：隐藏后缀分类先于可见重放，冲突优先

`evaluate_write_gate` 不得在发现可见同键同义后立即返回。必须先完成隐藏后缀分类，再按以下顺序决定：

1. 可见同键且策略不允许重放，或可见同键同义检查失败 → `conflict`。
2. 隐藏同键异义、两个隐藏同写、同写夹相关冲突 → `conflict`。
3. 仅隐藏相关后缀：按策略返回 `deferred_hidden` 或 `conflict`。
4. 仅隐藏同写：按策略返回 `deferred_hidden` 或 `conflict`。
5. 无上述阻断且可见同键同义 → `replayed_visible`。
6. 否则允许追加。

对 `grant.revoke` 的公开错误口径：

- 可见重复 + 隐藏同键异义 / 两个隐藏同写 / 同写夹冲突 → `E_GRANT_CONFLICT`，CLI 1，零追加。
- 可见重复 + 隐藏同键同义 → `E_GRANT_DEFERRED`，CLI 1，零追加。
- 可见重复 + 隐藏相关冲突 → `E_GRANT_CONFLICT`，CLI 1，零追加。
- 无隐藏阻断的可见重复 → 保持 `E_GRANT_REVOKED`，CLI 1，零追加。

必须补组合矩阵，不得只分别测试“可见重放”和“隐藏冲突”。`IDEMPOTENT_RETURN` 与 `IDEMPOTENT_DEFER` 的差异保持原策略定义；`UNIQUE_LIFECYCLE` 与 `AUDIT_APPEND_ONLY` 不回归。

## 3. 修复 R3：事件 UUID 时间派生显式 at，不读全局墙钟

- `_commit_raw` 在非 monotonic 且未显式给 `at` 时，只通过注入时钟读一次并生成 `at`。
- 事件 `event_id` 的 UUIDv7 时间部分必须派生自本次已确定的 `effective_at` 或已解析的 `at`，不得再调用无参数 `uuid7()` 读取 `clock.now_ms()`。
- 奠基前显式 `at` 路径全局墙钟读取次数必须为 0；默认路径注入时钟读取次数必须为 1；monotonic 路径仍只读一次注入时钟。
- 测试夹具 `seed_grant_revoked` 同步使用同一显式时间派生，避免测试缝保留旁路。
- 不得改变事件 `at`、哈希链、CAS 或 UUIDv7 格式/版本。

## 4. 写集、证据与止损

- 预期写集仍为 attempt 25 的 9 路径；不得新增生产模块、事件类型或测试文件。
- 先新增/调整测试并保存真实红测，再改生产代码，保存同断言绿测；不得用导入错误、夹具错误或删除断言冒充红测。
- 必须复跑：`tests.test_ledger_write_tx`、`tests.test_ledger_time_view`、`tests.test_m10_grant`、`tests.test_arch_ratchet_anchor`、`tests.test_ledger_view`；C-02–C-08 原命令；ARCH rev75/latest、棘轮、规则、diff check、行数/LF/单函数/零新增分号/零漂移审计。
- 保持 `ledger_store.py ≤423` 且净增≤0、`ledger_time_view.py ≤400`、`ledger_write_tx.py ≤400`、`grant.py ≤400`，`grant.py:136` 时钟钉点不动。
- 不跑全量 discover、不请求 HostReview、不写 canonical report/review request/review result、不写 Git、不推进 Batch 2 或 T02。
- 若修复需要越出 9 路径、新增模块/事件类型、突破行数预算、改 ARCH/图纸/通道配置或绕过行为门，立即停止并返回 `propose_pending`。
- 本次修复后再出现同类行为缺陷，按操作员高密度监督规则累计；不得原样盲派第三轮。
