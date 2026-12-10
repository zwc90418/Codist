# DRW-0064/T01 全写入口统一收敛：正式实施裁决

> 时间：2026-12-10T02:34:56+08:00  
> 状态：操作员已签批，允许按七批方案实施；T01 范围显式扩张，T02 仍不启动。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`  
> 方案：`dispatch/M10/root-convergence-final-plan.md`

## 1. 结论与路线选择

采用“唯一写事务门禁 + 显式入口策略 + 可恢复副作用意图 + Strangler 七批迁移”。新建 `src/codist/ledger_write_tx.py`，归属 `ledger/io`；纯域契约留在 `ledger_time_view.py`；普通事件物理提交仍由 `ledger_store.py` 独占；`_ledger_recover.py` 只保留恢复特权。

**ARCH 路线选择：保留 DRW-0064 rev3，不升图、不重钉 plan，使用精确、一次性的 `operator.override` 允许新模块在正式转正前临时未映射。**

依据：

1. 只读合规审计确认，新增模块会触发 ARCH modules 变化与 REQ-94 文档评审；当前 REQ-94 delta 路由已有实证阻断（B84：rev76 占位前报不可继承、跨分片键冲突）。
2. seq 2079 已全局启用文档评审政策（B78），继续走 ARCH rev77/78 → plan rev44 → DRW-0064 rev4 会形成三级联，且 DRW-0064 amend 预算已用 3/3。
3. 操作员本次明确批准新模块、七批范围及“合法路径不可行时最小显式绕过”。因此不重复已失败的正式路由，不伪造 `arch check` 绿。
4. 在正式 ARCH 转正前，`arch check` 对新模块预期报告 `E_ARCH_MODULE_UNMAPPED`；该事实必须与精确 override 同时可见，并在验收决策中记为独立的 `operator-waived/arch-mapping-deferred`，不得写成 `arch check=0`。
5. 正式 ARCH 转正与影响面补登债务 owner=supervisor，due=M10C closure 前；若 T01 官方 HostReview 将未映射判为 P0/P1，则停止接受并按 findings 修复或升级，不得隐瞒。

## 2. 一次性 override 的精确范围

将落一条 `operator.override`，scope 固定为：

```json
{
  "kind": "root_convergence_arch_mapping_deferral@1",
  "drawing_id": "DRW-0064",
  "revision": 3,
  "task_id": "T01",
  "purpose": "root-convergence-write-gate",
  "allow_unmapped_module": "src/codist/ledger_write_tx.py",
  "intended_mapping": {"component": "ledger", "layer": "io", "status": "planned"},
  "bypassed_checks": ["E_ARCH_MODULE_UNMAPPED", "W_ARCH_PLANNED_MATERIALIZED"],
  "defer_arch_revision_to": "before M10C closure",
  "owner": "supervisor"
}
```

边界：

- 只允许 `ledger_write_tx.py` 这一新文件临时未映射；不允许其它未映射文件。
- 不修改 `arch_model`、不全局消费 override、不把 warning 当绿、不放宽其它 ARCH 规则。
- 不授权新增事件类型、改写历史账本、删除 AC case、加 skip/expectedFailure 或削弱 CAS/哈希链。
- 不授权 T02、PR #6 合并或 M10C 收口。

## 3. T01 范围扩张与批次

操作员本次签批覆盖三方方案全部七批，明确扩张 T01 原 REQ-210/AC-236 的实现范围。以下超出 AC-236 本体的项目按授权范围实施，并在收据、累计 diff 与评审简报中单列，不包装成“原契约自然推导”：

- N-05 同码不同 finding 的精确豁免绑定；
- 真实 worker 启动门与租约交接原子性；
- P2/预算/队列/closure 文件副作用的崩溃恢复；
- `review_channel` 去动态化等 OP-02 遗留项仅在确有需要时按最小范围处理。

七批顺序不变：

| 批次 | 目标 | 准出 |
|---|---|---|
| Batch 0 | 评审通路与提示词链接化 | 两文件提交；真实 prompt <1 MiB；两通道可读链接字节 |
| Batch 1 | 中央写事务 + `grant.revoke` 纵向样例 | 四场景、并发、生效边界、旧调用拒写、旧链回放全绿 |
| Batch 2 | 注册、授权与快照 | 四类注册与底层子门统一消费可见视图；快照争用/重启可恢复 |
| Batch 3 | 图纸生命周期与队列 | 多事件部分成功、隐藏激活不出队、旧队首 CAS、精确豁免 |
| Batch 4 | 派工、提交、评审与 P2 | 隐藏 `started` 零启动、review tick 同时点去重、P2 新旧 WAL 恢复 |
| Batch 5 | 督导恢复、租约与收口 | 每个断点两次冷启动；事件/文件/epoch/执行次数符合协议 |
| Batch 6 | 退役与总验收 | 生产裸写清零、覆盖三层登记、全量差分无新增失败、正式 HostReview P0/P1=0 |

## 4. 写集口径

只有禁止写集是硬边界；下列为预期影响面，不是允许列表。worker 可在禁写集内选择更优实现，但超出预期影响面必须说明理由并更新实际写集证据。

- **核心**：`ledger_write_tx.py`、`ledger_time_view.py`、`ledger_store.py`、`ledger_core.py`、`_ledger_recover.py`、`ledger_query.py`、`ledger_view.py`。
- **注册/图纸**：`registration_transaction.py`、`prd.py`、`arch_register.py`、`arch_snapshot.py`、`milestones.py`、`drawing.py`、`drawing_rituals.py`、`drawing_relations.py`、`activation.py`、`grant.py`、`evidence_waiver.py`、`closure.py`、`closure_debt.py`。
- **派工/评审/督导**：`dispatch.py`、`submit.py`、`review.py`、`review_inputs.py`、`review_checks.py`、`review_channel.py`、`review_debt.py`、`worker.py`、`worker_runtime.py`、`worker_budget.py`、`supervisor*.py`、`flow_model.py`、`gate_adjudication.py`。
- **测试**：既有受影响测试优先；新增 `tests/test_ledger_write_tx.py` 与必要的入口语义测试文件。不得删除或弱化既有断言。
- **永久禁写**：`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`dispatch/**`、`run/**`、`.codist/**`、`.git/**`、`docs/claude/**`，以及 `clock.py`、`arch_clock.py`、`arch_cas.py`、`channel_adapter.py`、`process_tree.py`。

每个批次开工前由督导冻结该批实际写集与保护快照；worker 不写 Git、不请求 HostReview、不跑全量 discover。

## 5. 中央事务硬约束

1. `entrypoint_id`、策略、允许事件类型与角色由中央登记表绑定，调用方不能自选宽松策略。
2. 业务回调只收不可变 `WriteView`；物理后缀只交中央策略，不得进入业务前件。
3. 锁内只验一次物理链、读一次时钟、派生一次可见前缀；生效后显式 `at` 在读钟前拒绝。
4. 锁外预期头与锁内实测尾分开记录；物理尾 CAS 不削弱。
5. 角色、能力与同键语义相等在返回幂等结果前核验。
6. 每个事件落盘后更新会话尾与可见前缀；多事件写不得沿用第一笔之前的视图。
7. 结果区分 `appended_visible`、`appended_hidden`、`replayed_visible`、`deferred_hidden`、`conflict`、`rejected`。
8. 隐藏写入必须能在后续 tick 或冷启动按新截止时刻重放/结算，不依赖原进程或原 `Future`。
9. 文件副作用必须可由已固化输入确定性重建，或在提交前持久化内容寻址、可唯一绑定事件的意图/字节。
10. 锁内禁止普通文件 IO、全树扫描、子进程和投影应用；只允许原始账本/HEAD/段写与必要提交复核。
11. 真实 worker 启动必须独立验证可见 `started`、`dispatch_id/run_id` 与有效租约；隐藏 `started` 零启动。
12. 租约交接采用“预留 → 可见事件 → 幂等轮转”，保住跨项目 session 唯一性、旧 epoch 失效与 key 不入仓。

## 6. C-01 一次性验收例外

- 原命令：`{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time`（历史 red 步骤）。
- 原登记 SHA-256：`af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`。
- 机器事实始终保持 `missing/open`；验收决策另记 `operator-waived`，绑定 T01/rev3、C-01、原命令、原 SHA、受审包与一次性用途。
- 不得新增通用 `red_evidence_waiver@1` schema，不得把当前绿输出冒充历史红证，不得倒填 mtime。

## 7. 高密度监督与升级

- 同任务两次修复不收敛，或文档注册审查/干跑两次不过：立即停止原样重试并分类。
- 属不影响实际效果的历史证据/工程严谨性缺口：按操作员超级授权直接显式绕过，记对象、规则、原因、范围、owner、到期/补正条件，继续推进。
- 否则立即派 `agy / gemini-4-carbon-high / high / 只读` 调查；督导结合代码、契约、证据与成本裁决，不照单全收。
- 调整方案后再失败不收敛：①确认原方案偏差则换通道调查纠偏；②判断架构级问题则双通道调查，得出可信最优方案才执行，否则等待操作员；③认为超出预期直接停止等待决策。
- 每个批次保留独立证据与回退点；已产生新持久事实后只能向前协调，不能回退到丢事实版本。

## 8. 验收

- C-02–C-08、F-01–F-04、P-01–P-10、N-01–N-05 对应真实入口正反例。
- 中央门禁四场景、多事件部分成功、崩溃冷启动、并发头推进、同键异义、快照争用、租约竞争。
- 受影响注册、恢复、评审桥、P2、队列、budget、closure 专项。
- 规则、三种账本校验、棘轮/指纹、便携性；`arch check` 的未映射结果与精确 override 分别可见，不得冒充全绿。
- 隔离副本重建修前 WIP，与候选在同解释器/平台/依赖/TEMP/ACL 下跑全量 discover；测试消失、新 skip/unexpectedSuccess、新增 failure/error、同 ID 新错误均阻断。
- 正式累计 HostReview `@2` 经 `codist.review check` 验真，P0=0/P1=0，剩余 P2 有 owner/due/复核归宿。
- T01 `completed → reviewing → accepted` 后立即精确提交、push 并更新 PR #6；不启动 T02。
