# DRW-0064/T01 全写入口统一收敛：督导审议修订稿

> 时间：2026-12-10T02:07:04+08:00  
> 输入：agy carbon high 调查报告 `dispatch/M10/investigation-t01-root-convergence-carbon-high.md`（SHA-256 `ff5df815c27ff97328d144c985c45f71c13cf7c86fb8c86865a134a0afc8c4fe`）  
> 授权：`operator@2026-12-10T01:47:51+08:00:t01-root-convergence-investigation#DRW-0064/T01`  
> 状态：督导第一轮审议完成，待 codex astra 独立审查；不是实施授权。

## 1. 结论

**接受 agy 的根治方向，不接受其方案原文直接实施。**

方向判断成立：继续按文件清单补洞无法收敛，必须建立唯一写事务门禁，统一消费锁内可见前缀、物理后缀、前件、幂等、CAS、单次读钟、写后可见性与副作用结算。

但 agy 报告存在六类必须先修的问题：

1. 写点统计与 OP-00–09 对照有事实错误；
2. 把 IO 事务执行器放进 `_ledger_recover.py` 违反职责归属；
3. 文件副作用协议仍要求在账本锁内写债表/预算/队列/租约，违背锁边界纪律；
4. `Ledger.append` 兼容壳若保留隐式默认策略，会重新成为绕过门禁的后门；
5. “全量 unittest discover 必须全绿”与当前 B74 基线冲突，不能作为可执行准出；
6. C-01 豁免需要真实 schema/代码或显式 override 路径，当前 `grant` 闭集并不存在 `red_evidence_waiver@1`。

修订后的推荐架构是：**纯域写视图/策略留在 `ledger_time_view.py`，IO 事务会话新建 `ledger_write_tx.py`（ledger/io），原始提交仍由 `ledger_store.py` 独占；业务入口全部显式传策略；可变副作用走 outbox/重放，不在账本锁内写文件。**

## 2. 督导独立核验与勘误

### 2.1 写点统计

只读 AST 审计脚本 `run/root-convergence-supervisor-audit.py` 扫描 `src/codist/*.py` 与 `scripts/*.py` 共 193 个文件，结果落 `run/root-convergence-supervisor-audit.json`。

- 现有登记表 `tests/test_ledger_time_view.py:6383–6440`：**56 个登记项，其中 55 个非零，60 处调用，覆盖 21 个模块**。
- agy 报告“55 个写点、19 个模块”只对了非零项数量，模块数错误。
- 全仓另有 78 处 `Ledger(...)` 构造、153 处账本视图/时间调用、174 处候选文件副作用调用；这些是审计线索，不等于都是缺陷。
- 因此最终登记表应以“登记项 + AST 实际写边 + 运行时触发集”三者对齐，不能沿用报告中的 19 模块口径。

### 2.2 行数事实

以下行数由当前工作树 `splitlines()` 实测，与 agy 报告一致：

| 模块 | 当前行数 | 现行上限/说明 |
|---|---:|---|
| `ledger_time_view.py` | 207 | 400 |
| `_ledger_recover.py` | 231 | 400 |
| `ledger_store.py` | 423 | 423 |
| `supervisor_wake.py` | 400 | 400 |
| `supervisor.py` | 400 | 400 |
| `supervisor_preview.py` | 400 | 400 |
| `supervisor_adhoc.py` | 399 | 400 |
| `submit.py` | 720 | 720 |
| `review.py` | 2069 | 2090 |
| `review_channel.py` | 1373 | 1402 |
| `review_debt.py` | 1980 | 1985 |
| `drawing.py` | 1675 | 1676 |
| `dispatch.py` | 789 | 791 |

结论：在调用点堆叠手工样板确实不可行；但“把执行器塞进恢复模块”不是正确的腾行方式。

### 2.3 OP-00–OP-09 对照必须重做

agy 报告 §6 对统一计划的描述有多处错配。以 `docs/codist_optimal_remediation_plan.md` 原文为准：

- OP-01 是恢复链依赖闭包与干净 checkout 快检，不是“账本单调时间写侧契约”。
- OP-02 是 `review_channel` 去动态化与受测路径隔离，不是配置解析。
- OP-03a/b/c 才是评审债去重、历史/当前分流、影响面三步与治理队列。
- OP-04a/b/c 是时间/输入/编码、豁免与 cases 隔离、wait/TEMP。
- OP-05 是 AST 指纹棘轮与单文件二次分配。
- OP-06 是编审角色去形式化。
- OP-07a/b 是架构导航与静态可证 prescreen。
- OP-08a/b 是修复图插队与自动选测。
- OP-09a/b/c 是外部 E2E、DRW-0064/M10B 收口、M10C。

本根治方案实际主要吸收 OP-01 的依赖闭包纪律、OP-02 的评审桥问题、OP-04b 的豁免精确绑定、OP-05 的防作弊 AST 纪律、OP-08a 的写侧原子性；其余不能任意改写或宣布完成。

### 2.4 授权时间勘误

agy 报告 Batch 0 引用 `2026-12-09T21:46:40+08:00` 作为提示词链接化授权，错误。正确授权是 `2026-12-10T01:12:36+08:00`，见 `dispatch/M10/operator-authorizations.md`。

### 2.5 全量测试准出不可行

B74 已实跑：当前工作树 4689 项，248 failures / 41 errors / 3 skipped；base/head 对照也有大量共同红。因此不能把“unittest discover 全绿”作为本轮准出。

正确准出应为：

1. 写门禁专项与受影响入口专项全绿；
2. C-02–C-08 与既有必须门全绿；
3. 全量套件与修复前基线做失败集合差分，新增失败为 0；
4. 既有红逐项归类，不冒充已修；
5. 正式 HostReview P0/P1=0。

## 3. 对 agy 技术方案的具体修订

### 3.1 模块归属

**否决**把 `WriteTxSession` 放进 `_ledger_recover.py`。该模块职责是坏尾恢复、HEAD 读取与段恢复，不应承载通用业务写事务。

推荐：

- `ledger_time_view.py`（ledger/domain）：`WriteView`、`SuffixPolicy`、`WritePlan`、`WriteOutcome`、纯函数 `evaluate_write_gate` / `verify_post_write_visibility`。
- 新建 `ledger_write_tx.py`（ledger/io）：`WriteTxSession`、锁内编排、outbox 记录与重放接口。
- `ledger_store.py`（ledger/io）：保留 `Ledger` 门面、原始提交、HEAD/段轮转；迁出可纯化或可独立审批的辅助，避免超 423 行。
- `_ledger_recover.py`：保持恢复特权边界，不承接业务写事务。

新模块优先走 `arch.module.provisional` 映射到既有 `ledger/io`；若现行门禁不接受，则凭操作员本次明确授权做最小 override，并在最终方案中如实登记。不能声称“零新增模块且零 ARCH 影响”。

### 3.2 `write_tx` 契约

推荐签名语义：

```python
with store.write_tx(
    entrypoint_id="dispatch.request",
    policy=SuffixPolicy.UNIQUE_LIFECYCLE(...),
    explicit_at=explicit_at,
    expected_head=expected_head,
    decide=lambda view: plan,
) as tx:
    outcome = tx.outcome
```

硬约束：

- `entrypoint_id` 与 `policy` 对生产入口必填，不提供隐式默认。
- `WriteView` 为冻结数据类，包含 `gate_at`、`stamp_iso`、`visible`、`physical`、`head_hash`、`foundation_active`。
- 锁内只读一次物理链、只读一次钟、只派生一次可见前缀。
- `decide` 只能消费 `view.visible` 与 `view.gate_at`；物理后缀只由策略层消费。
- 追加前核物理尾 CAS；追加后计算 `post_visible`。
- 状态至少区分：`appended_visible`、`appended_hidden`、`replayed_visible`、`deferred_hidden`、`conflict`、`rejected`。
- 隐藏写入必须可通过后续 `replay/reconcile` 完成结算，不能只返回 `in_flight` 而无恢复路径。

### 3.3 兼容层

保留公开 API 签名，但 `Ledger.append` 不能保留“无策略直接写”的生产能力。

建议：

- `Ledger.append` 成为仅限兼容/测试夹具的薄壳，内部调用显式 `legacy_compat_policy`，并在事件/调用栈或配置中标记 `legacy_compat=True`。
- AST 门禁止生产业务模块调用 `append` / `append_planned`；只允许 `ledger_store.py` 内部、`ledger_write_tx.py`、恢复模块与明确测试夹具。
- `append_planned`、`record_grant`、`record_waiver` 全部改为 `write_tx` 的显式策略包装。
- `gate_view()` 旧三元组 API 在迁移期保留；新代码只使用 `WriteView`。完成迁移后再决定是否退役三元组，不能一次改断旧消费者。

### 3.4 子门传视图

所有会在锁内被调用的子门必须接受显式视图，禁止重新打开账本：

- `impact_gate(..., events=visible, physical=physical)`；
- `review_channel.backoff(..., view=view)` 与 `_already_dispatched(..., view=view)`；
- `_drawing_closed_reason(..., events=visible, physical=physical)`；
- `evaluate_authority`、终态信封核验、注册收据核验统一消费 `tx.view.visible`；
- `Ledger.find_event` 不得作为锁内业务前件来源；确需查询时使用已传入的 `visible`。

### 3.5 文件副作用：outbox + 重放，禁止锁内写文件

agy 的 Type-S/Type-P/Type-J 分类方向可用，但 Type-J 在账本锁内写 `P2-DEBT.json`、`budget.json`、`queue.json`、`lease.json` 不可接受。

修订协议：

1. **锁外准备**：内容寻址快照、证据子进程、候选字节与副作用试算。
2. **锁内提交**：只做内存判定、账本追加、HEAD/段更新；如需副作用，写一条轻量 outbox 记录（内容寻址，绑定事件 seq/hash 与目标文件）。
3. **锁后应用**：按 outbox 原子写目标文件；只有 `post_visible=True` 才允许推进反映当前可见状态的运行态。
4. **崩溃恢复**：重启时扫描已提交事件与 pending outbox，幂等补写；孤儿 outbox 不被任何事件引用时清理或忽略。
5. **特殊顺序**：
   - 注册快照/候选收据必须在账本提交前存在（Type-S 保持先写快照）。
   - 注册表、plan、closure 等派生投影在账本提交后重刷。
   - P2 债表、预算、队列、租约不得在账本锁内直接写；租约轮转尤其要先保证账本提交点可恢复，再完成租约文件轮转。

### 3.6 四类后缀策略

保留 agy 的四类策略方向，但需补两点：

- `AUDIT_APPEND_ONLY` 只允许 `capability.denied` 与 `system.recovered`；恢复写仍走独立恢复路径，不混入普通业务策略。
- 每类策略必须定义隐藏同写、隐藏冲突、可见重放、物理尾并发四种结果，以及是否允许锁后副作用。

### 3.7 覆盖门

运行时“全写入口 × 四场景”不能机械笛卡尔积。建议：

- 每个 `entrypoint_id` 声明适用场景集合；
- 不适用场景必须写 `N/A` 理由；
- AST 写边集、登记集、运行时真实触发集三者相等；
- 每个适用场景至少一条真实入口测试，禁止 mock 掉门禁/去重核心；
- 对中央 `write_tx` 本身做完整四场景与崩溃恢复测试。

## 4. 修订后的分批实施建议

### Batch 0：排空取证与提示词破墙

- 冻结当前 WIP、账本头、评审基线 `2246982d` 与 30 路径累计包。
- 在无在途施工轮时，仅提交 `review_lenses.py` 与 `tests/test_review_lenses.py` 的 >64 KiB baseline 链接化；不 push、不更新 PR。
- 实测 Codex/agy 两路 prompt 低于安全水线。

### Batch 1：中央写事务核心

- 新增 `ledger_write_tx.py`，在 `ledger_time_view.py` 增加纯域契约。
- 完成 `write_tx`、四类策略、CAS、单时钟、写后可见性、outbox/replay。
- 只迁 `Ledger` 内部与测试夹具，不迁业务入口。
- 准出：核心四场景、并发、崩溃恢复、旧回放兼容全绿。

### Batch 2：注册与底座

- 修 `registration_transaction` 丢弃 visible。
- 修 `_approve_ratchet` / `_approve_provisional` / `_record_review_fact` 物理链泄漏。
- 迁 `prd`、`arch_register`、`milestones`、`drawing` 注册写链。
- 明确每类注册制品的“快照→账本→投影”顺序。

### Batch 3：图纸/激活/授权

- 迁 `activation`、`grant`、`drawing` 生命周期、`drawing_rituals`、`supervisor_queue`。
- 修 F-04、P-01、P-02、P-09、N-03、N-05。
- 队列仅在激活事件 `post_visible=True` 时出队。

### Batch 4：派工/提交/评审/债表

- 迁 `dispatch`、`submit`、`review`、`review_channel`、`review_debt`。
- 修 F-01、F-03、P-03a/b、P-06、P-07、P-10。
- P2 债表走 outbox/replay，不在账本锁内写文件。

### Batch 5：督导/唤醒/收口

- 迁 `supervisor_wake`、`supervisor`、`supervisor_loop`、`supervisor_adhoc`、`closure`。
- 修 F-02、P-05、N-02。
- 完成隐藏终态、预算、停机、租约与 closure 投影的可见性结算。

### Batch 6：封旧路与总验收

- 生产业务模块零直接 `append` / `append_planned`。
- `legacy_stamp` 生产调用归零。
- AST 写边、登记集、运行时触发集对齐。
- 受影响专项 + C-02–C-08 + 全量失败集合差分 + 正式 HostReview。

## 5. 合法性与最小绕过建议

1. **新模块**：优先 `arch.module.provisional` 到 `ledger/io`；若被现行门禁阻断，使用操作员本次明确授权做最小 override，不假装零 ARCH 影响。
2. **超声明写集**：本次操作员已授权全写入口根治，允许跨出 T01 原声明；最终实施前仍须列出精确写集并核对 `forbidden`。
3. **C-01**：当前 `GRANT_SCOPE_FIELDS` 无 `red_evidence_waiver@1`，`worker_receipt._verify_red_evidence` 只认原文件。可行路径二选一：
   - 新增显式 `red_evidence_waiver@1` 授权类型与只认账本已验证授权的豁免分支；
   - 或本次不走该分支，凭操作员 override 完成验收并永久登记 waived 状态。
   两者都不能伪造原文件。
4. **历史证据**：保留原登记 SHA-256 `af4ed40f...406` 与缺失事实；新红测只能证明当前实现，不能冒充历史红证。
5. **规则绕过**：仅在最终方案明确列出“绕过哪条、为什么合法路径不可行、谁授权、如何留痕、如何回滚”。不得把绕过写成合规。

## 6. 交 codex astra 审查的重点

请 astra 独立判断：

1. `ledger_write_tx.py` 新模块 + `ledger_time_view.py` 纯域契约是否比 agy 的 `_ledger_recover.py` 方案更符合 R3/R16 与现有分层；
2. `write_tx` 的显式策略 + 兼容壳隔离是否足以封死旧旁路；
3. outbox/replay 协议是否能同时满足 P2 债表、预算、队列、租约与 closure 的崩溃一致性；
4. 注册类副作用是否必须采用逐类顺序，而非统一“账本先/文件先”；
5. `post_visible` 与隐藏事件重放模型是否完整；
6. C-01 豁免应走 schema 扩展还是 operator override；
7. 六批迁移顺序是否存在依赖倒置或无法回滚点；
8. 最终验收采用“专项全绿 + 全量差分无新增失败 + HostReview P0/P1=0”是否足够；
9. 是否仍有第五处以上独立生产缺陷未被 agy 覆盖；
10. 给出必须修改、建议修改、可接受三项清单与最终推荐。
