# DRW-0064/T01 全写入口统一收敛：三方汇合最优方案

> 时间：2026-12-10T02:15:07+08:00  
> 状态：方案定稿，待操作员签批实施；不是实施授权，不是正式 HostReview。  
> 授权锚点：`operator@2026-12-10T01:47:51+08:00:t01-root-convergence-investigation#DRW-0064/T01`  
> 输入：
> - agy carbon high：`dispatch/M10/investigation-t01-root-convergence-carbon-high.md`，SHA-256 `ff5df815c27ff97328d144c985c45f71c13cf7c86fb8c86865a134a0afc8c4fe`
> - 督导修订：`dispatch/M10/root-convergence-supervisor-review.md`，SHA-256 `39475818e297ea7244a093135306a1b7f16884e116226eeb1d497736d25affab`
> - codex astra：`dispatch/M10/root-convergence-astra-review.md`，SHA-256 `df41af965f60d2c940850c960864070cec91a3a106a12fc6f71293de29d06da1`
> - 统一计划：`docs/codist_optimal_remediation_plan.md`，SHA-256 `29d007a5fda88a68b783f79e9faf77ea09a16c68af1d6b0bcc385d8b7d9d7746`

## 一、结论

**采用“唯一写事务门禁 + 显式入口策略 + 可恢复副作用意图 + Strangler 七批迁移”。**

三方一致认为：继续按文件清单补洞无法收敛；必须让业务前件、幂等/后缀判定、物理追加、对外生效与副作用结算引用同一次决定。

最终方案在 agy 方向基础上，吸收督导与 astra 的阻断修正：

1. 新建 `ledger_write_tx.py`（`ledger/io`），不把通用写事务塞进 `_ledger_recover.py`。
2. 生产入口必须显式声明 `entrypoint_id` 与策略；`Ledger.append` 兼容壳不得成为隐式写权后门。
3. 业务判定只收不可变可见视图；物理后缀、权限与策略由中央门禁绑定。
4. 文件副作用必须能在崩溃后重建：要么由已固化输入确定性重建，要么在提交前持久化可唯一绑定事件的意图/字节。
5. 真实 worker 启动必须独立验证可见 `started`、运行身份与有效租约；隐藏 `started` 零启动。
6. 多事件写、租约交接、P2 债表、预算、队列、closure 投影分别定义部分成功与重放协议。
7. 验收采用“专项全绿 + 全量失败集合差分无新增失败 + 正式 HostReview P0/P1=0”，不要求把 B74 的既有全仓红测清零。

## 二、已确认的事实边界

- 当前 T01 未受理，PR #6 未更新、不合并，T02 未授权。
- 第四次实施在动代码前触发硬止损；本轮零生产/测试改动，提示词链接化未实施，本次官方 HostReview 未派发。
- 现有写入口登记表为 **56 项、55 项非零、60 处调用、21 个模块**；另有恢复、HEAD 维护、文件投影、运行态与测试夹具写边，不能把 55 当独立业务入口数。
- 已实证 F-01–F-04 与 P-01–P-07；P-08/P-09 是隐藏事实泄漏风险，P-10 是 F-03 子门证据。N-01–N-05 为后续源码发现，不能表述为全部已动态复现。
- 关键模块已封顶或接近封顶：`ledger_store.py 423/423`、`supervisor_wake.py 400/400`、`submit.py 720/720`、`drawing.py 1675/1676`、`review_debt.py 1980/1985`。
- B74 全量基线已有 248 failures / 41 errors / 3 skipped；全量 discover 全绿不是本轮可执行准出。
- C-01 原红证仍缺，原登记 SHA-256 为 `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`。任何豁免都保持 `missing/open` 与 `operator-waived` 并列，不写成 `verified`。

## 三、目标架构

### 3.1 模块职责

| 模块 | 职责 | 约束 |
|---|---|---|
| `ledger_time_view.py`（ledger/domain） | `WriteView`、`SuffixPolicy`、`WritePlan`、`WriteOutcome`、纯函数门禁与可见性计算 | 零 IO、零墙钟；业务视图深只读 |
| `ledger_write_tx.py`（ledger/io，新增） | `WriteTxSession`、锁内编排、入口权限绑定、多事件续步、副作用意图持久化接口 | 不承载具体业务规则；通过窄接口调用 `ledger_store` 原始提交，避免运行时循环 |
| `ledger_store.py`（ledger/io） | `Ledger` 门面、原始提交、HEAD/段轮转、兼容壳 | 普通事件物理提交唯一所有者；不得承载通用业务编排 |
| `_ledger_recover.py`（ledger/io） | 坏尾/HEAD/段恢复与 `system.recovered` 特权 | 不承接普通业务写事务 |
| 各资源所有者 | P2 债表、预算、队列、租约、closure 投影的原子应用与重放 | 账本锁外执行；按事件身份/版本/CAS 幂等 |

新模块优先走正式 ARCH 映射/转正流程；若实测受阻，按本方案 §7 的限时例外处理。不能声称“零 ARCH 影响”。

### 3.2 中央写事务契约

生产入口统一使用：

```python
with store.write_tx(
    entrypoint_id="grant.revoke",
    policy=SuffixPolicy.IDEMPOTENT_RETURN(...),
    explicit_at=explicit_at,
    expected_head=prepared_head,
    decide=decide,
) as tx:
    outcome = tx.outcome
```

硬约束：

- `entrypoint_id`、策略、允许事件类型与角色由中央登记表绑定，调用方不能自选宽松策略。
- `WriteView` 为冻结数据类；`visible` 为不可变事件序列，业务回调不能访问或修改 `physical`。
- 锁内只读取并验证一次物理链，只读取一次时钟，只派生一次可见前缀。
- 生效边界由物理链中真实 0064 激活事件决定；生效后显式 `at` 在读钟前拒绝。
- 锁外预期头与锁内实测尾分开记录；物理尾 CAS 防准备期漂移。
- 角色、能力与同键语义相等在返回幂等结果前核验。
- 每个事件落盘后更新会话尾与可见前缀；多事件写不能沿用第一笔之前的视图。
- 结果至少区分：`appended_visible`、`appended_hidden`、`replayed_visible`、`deferred_hidden`、`conflict`、`rejected`。
- 隐藏写入必须能在后续 tick 或冷启动中按新截止时刻重放/结算，不依赖原进程或原 `Future`。

### 3.3 后缀策略

保留四类策略，但由中央入口登记表限定适用范围：

1. `IDEMPOTENT_RETURN`：注册、授权、关图、收口等可见重放；隐藏同写延迟，隐藏冲突拒绝。
2. `IDEMPOTENT_DEFER`：督导状态推进、review tick、adhoc 恢复；隐藏同写/相关后缀零追加、零结算。
3. `UNIQUE_LIFECYCLE`：dispatch/custom/adhoc 新生命周期；撞号拒绝，受控恢复除外。
4. `AUDIT_APPEND_ONLY`：仅 `capability.denied` 与恢复器的 `system.recovered`。

每类策略必须定义：可见重放、隐藏同写、隐藏冲突、并发头推进、同键异义、两个隐藏同写、同写夹相关冲突的结果。

### 3.4 兼容与封旧路

- 保留 `Ledger.append` / `append_planned` 签名，但生产裸写必须由运行时许可拒绝。
- 写权来自中央事务许可，不来自 `locked=True`、调用栈、环境变量或调用方自报 `legacy_compat=True`。
- 历史测试种子只能写隔离临时根；`dispatch/M9/ledger_task_event.py` 等旧 helper 必须证明不能借生产门面绕过前件。
- 旧 `gate_view()` 三元组在迁移期保留；新代码从首日起只用 `WriteView`。第六批决定退役或只读兼容范围。
- `prepare_append_payload`、注册收据子门、review policy 子门、终态信封核验全部改为消费显式可见视图，禁止锁内重开账本。

### 3.5 副作用可恢复提交点

采用“确定性重建优先，意图文件兜底”：

1. **可由已固化输入确定性重建**：复用事件 payload、不可变快照、内容摘要与操作键；重放时重新生成目标字节。
2. **无法确定性重建**：在账本提交前持久化内容寻址的意图/字节，由已验证事件唯一选中；避免两个文件互引哈希形成双写窗口。
3. **目标已写、确认未写**：按事件身份、目标版本与内容哈希验证后幂等完成。
4. **不得新增未登记事件类型**：rev3 明禁新增事件类型，不暗加 `outbox.pending`；意图文件是运行态/侧证，不是新账本事实。
5. **锁内禁止普通文件 IO**：账本锁内只允许原始账本/HEAD/段写与必要提交复核；全树扫描、子进程、投影应用、债表/预算/队列/租约写均在锁外。

### 3.6 真实启动门与租约交接

- 常驻与 adhoc 启动前，必须在可见视图中确认 `started` 已成立，并绑定 `dispatch_id/run_id` 与有效租约。
- `requested → started`、事件落盘、pool submit、进程启动确认四个断点分别可恢复。
- 外部通道不能证明是否已启动时，保留待核对状态，禁止盲目重发。
- 租约交接采用“预留 → 提交可见事件 → 幂等完成轮转”；无事件预留可撤销，有事件预留只能完成或显式处理冲突。
- 保住跨项目 session 唯一性、旧 epoch 失效、key 不入仓三项现有保证。

## 四、全写入口迁移范围

按六类登记，不按“55 个调用”机械计数：

1. **账本核心与恢复**：`Ledger` 公开写方法、原始提交、HEAD 维护、段轮转、恢复特权。
2. **注册底座**：`registration_transaction`、PRD、ARCH、milestones、drawing 注册与收据子门。
3. **文档生命周期与授权**：activation、grant、drawing close/reopen/waiver/amend、drawing rituals、queue admission/出队。
4. **派工/提交/评审/债表**：dispatch、custom dispatch、常驻/adhoc 启动、worker runtime、submit、review、review channel、review debt。
5. **督导运行态与收口**：wake、budget、adjudication journal、lease、adhoc finalize、冷启动、closure。
6. **文件投影与测试夹具**：registry、plan、closure、P2 债表、run 状态、评审发布、隔离根种子写。

每个入口登记：公共入口、实际提交边、可观察副作用、当前锁点、前件来源、幂等键、CAS、时间来源、写后验证、适用场景与真实测试。

## 五、七批实施顺序

### Batch 0：基线与评审通路

- 排空，冻结 WIP、账本头、受保护文件与 `2246982d` 累计基线。
- 仅提交 `review_lenses.py` 与 `tests/test_review_lenses.py` 的 >64 KiB baseline 链接化；不 push、不更新 PR。
- 验证大型 baseline、小型 baseline、delta、完整 `evaluate()` 与 Codex/agy 两通道可读性。
- 准出：prompt 明显低于 1 MiB，且评审快照确实包含链接化代码。

### Batch 1：中央事务与真实纵向样例

- 新建 `ledger_write_tx.py`，在 `ledger_time_view.py` 增加纯域契约。
- 先接 `grant.revoke`，验证截止时点、隐藏同键、物理尾 CAS、旧 CLI 错误语义与旧调用拒写。
- 准出：中央四场景、并发、生效前后边界、旧链回放与纵向样例全绿。

### Batch 2：注册、授权与快照

- 迁 `registration_transaction`、PRD、ARCH、milestones、drawing 注册及底层审批、收据子门。
- 覆盖 P-04/P-08、N-01/N-04/N-05、同 revision 异内容争用、快照/投影缺失后的重启。
- 准出：四类注册制品与底层写方法全部经中央门禁；快照顺序逐类明确。

### Batch 3：图纸生命周期与队列

- 迁 activation、grant、drawing close/reopen/waiver/amend、drawing rituals、queue admission/出队。
- 覆盖 F-04、P-01/P-02/P-09、N-03/N-05、多事件部分成功、隐藏激活不出队、旧队首 CAS。
- 准出：本族真实入口与副作用重放全绿。

### Batch 4：派工、提交、评审与 P2

- 迁 dispatch、custom dispatch、常驻/adhoc 启动、worker runtime、submit、review、review channel、review debt。
- 覆盖 F-01/F-03、P-03a/b/P-06/P-07/P-10、隐藏 `started` 零启动、review tick 同时点去重、P2 新旧 WAL 恢复。
- 准出：调用链生产者与不可逆消费者同批完成，不留半轨。

### Batch 5：督导恢复、租约与收口

- 迁 wake 终态、预算、裁决 journal、lease、adhoc finalize、冷启动与 closure。
- 覆盖 F-02、P-05、N-02、event 已落但 HEAD/投影/确认缺失、旧 lease 竞争、晚到重放。
- 准出：每个断点冷启动两次，事件数、文件字节、epoch 与实际执行次数符合协议。

### Batch 6：退役与总验收

- 清生产裸写与 `legacy_stamp` 旧路。
- 核对公共入口、提交边、副作用三层登记与运行时触发集。
- 跑受影响专项、C-02–C-08、全量失败集合差分与正式累计 HostReview。
- 准出：P0/P1=0、旧 finding 不复发、新旁路零遗漏、C-01 机器结果与签批例外分别可见。

## 六、与 OP-00–OP-09 的最终对照

| 原包 | 处置 |
|---|---|
| OP-00、OP-01 | 吸收零写基线、恢复依赖闭包、干净 checkout 快检；保留独立恢复包与 V3 对抽取未验收 T01 的限制。 |
| OP-02 | 吸收 `backoff` 同视图接缝与宿主快照隔离验证；`channel_argv_guard`、`review_host`、去动态化、POSIX 探针仍按原包验收。 |
| OP-03a/b/c | 保留债务按图去重、历史/当前分流、影响面三步与治理队列；本次只核销 P2 重放/可见视图接缝。 |
| OP-04a/b/c | 吸收所需时间语义与精确豁免绑定；claims 已有交付独立引用，cases 隔离另证，编码/wait/TEMP 保留原归属。 |
| OP-05、OP-06 | 吸收新增写边与 AST 指纹防回退；二次分配、隔离白名单、三级 diff 规约分别保留。 |
| OP-07a/b、OP-08a/b | 吸收队列 admission 锁内复核；导航、prescreen、完整修复插队、动态恢复、观察式选测暂留原包。 |
| OP-09a/b/c | 延期到各自准入条件；不得用 T01 专项绿提前关闭外部 E2E、M10B/M10C 收口。 |

## 七、合法性与最小绕过矩阵

| 事项 | 优先合法路径 | 若受阻的最小绕过 | 留痕 |
|---|---|---|---|
| 新模块 `ledger_write_tx.py` | 正式 ARCH 映射/转正与影响面评估 | 限时 `ledger/io` 例外，绑定文件、owner、到期、补登人 | 具体门码、授权串、ARCH 债务 |
| 超 T01 声明写集 | 尽量在 `forbidden` 内实施并披露实际写集 | 操作员本次根治授权覆盖；禁写/契约变更仍单列 | 写集对照、收据、评审简报 |
| C-01 原红证缺失 | 无纯机器合法路径 | 一次性 `operator-waived` 验收例外，保留 `missing/open` | T01/rev3、C-01、原命令、原 SHA、受审包、一次性用途、债务 |
| B74 全量差分 | 隔离副本重建修前 WIP 基线 | 无；这是验证方法，不是规则绕过 | 同解释器/平台/依赖/TEMP 条件、测试 ID 差分 |
| 正式评审 | 完整累计包 + 独立 HostReview | 不得绕过 P0/P1=0 与报告验真 | `codist.review check`、报告 SHA、受审包 SHA |

## 八、验收标准

### 8.1 必须全绿

- C-02–C-08 原注册命令；C-01 单列。
- F-01–F-04、P-01–P-10、N-01–N-05 对应真实入口正反例。
- 中央门禁四场景、多事件部分成功、崩溃冷启动、并发头推进、同键异义、快照争用、租约竞争。
- 受影响注册、恢复、评审桥、P2、队列、budget、closure 专项。
- `arch check`、规则、账本三种校验、棘轮/指纹、便携性。

### 8.2 全量差分

在相同解释器、平台、依赖、测试集合与 TEMP/ACL 条件下，对修前 WIP 与候选运行全量 discover，比较测试 ID、结果类别与失败原因：

- 测试消失 = 阻断；
- 新 skip / unexpectedSuccess = 阻断；
- 新增 failure/error = 阻断；
- 同 ID 换成新错误 = 阻断；
- 既有无关红可留债，但不得冒充已修。

### 8.3 正式验收

- 正式累计 HostReview `@2` 经 `codist.review check` 验真；
- P0=0、P1=0；
- 剩余 P2 有 owner/due/复核归宿；
- C-01 的机器 `missing/open` 与操作员 `operator-waived` 同时可见；
- 实际写集、受保护文件零漂移、累计 diff 与报告绑定完整。

## 九、不可绕过的底线

1. 历史事件字节、哈希链、原始收据与正式评审记录保持可验。
2. 隐藏授权不能放行，隐藏终态不能结算，隐藏启动不能执行。
3. 锁外准备物、孤儿意图、过期租约、调用方自报身份不能成为授权来源。
4. 不伪造红证、不倒填 mtime、不把当前绿输出冒充历史红证。
5. 不靠改校验器、删断言、加 skip/expectedFailure 求绿。
6. 禁写集、注册许可、旧 epoch 隔离与逐例棘轮不得偷偷放宽。
7. 只有完整、哈希绑定的累计包与有效独立报告可进入正式验收。

## 十、需操作员签批的三项

1. **实施范围与 ARCH 路线**：推荐批准新增 `ledger_write_tx.py` 及七批边界；先走正式映射，受阻时签限时例外。
2. **C-01 一次性验收例外**：推荐签范围精确的 `operator-waived`，保留原 SHA 与缺件事实，不新增长期通用豁免 schema。
3. **B74 全量差分执行**：推荐允许在隔离副本重建修前 WIP 基线并执行全量差分，作为新实施裁决的明确准入。

**签批后下一步：** 督导据此编写正式实施裁决与精确写集，排空后先执行 Batch 0，再派独立实施 worker；当前仍不启动 T02。
