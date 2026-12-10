# DRW-0064/T01 根治实施 Batch 1：中央写事务与 grant.revoke 纵向样例

> 时间：2026-12-10T03:00:03+08:00  
> 状态：操作员已签批，允许执行 Batch 1；不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`  
> 上位裁决：`dispatch/DRW-0064/T01/adjudication-root-convergence-implementation.md`

## 结论

Batch 0 已完成并精确提交为 `5ff0f4dca059f356f676c9c953148b04ad3d0aca`（仅 `review_lenses.py` 与 `tests/test_review_lenses.py`）。真实 baseline prompt 从 1,000,989 降至 6,342 字符，Codex/agy 只读载荷分别 6,506/6,377 字符，完整 diff 仍由机器上下文与持久化 materials 绑定。

本批只建立中央写事务门禁，并把 `grant.revoke` 作为第一条真实纵向迁移样例。不得提前迁移其它业务入口，不得把兼容期旧路径误称为已收敛。

## ARCH 一次性例外已落账

- `operator.override` seq **2157**，hash `18e3f892bdff0adc1016b2ab66e9f1e6ca9ff2c19ed70c36dd29bf3066f1ee70`。
- scope 严格等于上位裁决 §2：仅允许 `src/codist/ledger_write_tx.py` 临时未映射，intended mapping=`ledger/io/planned`。
- 只绕过 `E_ARCH_MODULE_UNMAPPED` 与 `W_ARCH_PLANNED_MATERIALIZED`；owner=supervisor，due=before M10C closure。
- `arch check` 必须继续如实报告未映射/planned 事实，不得改 ARCH、校验器或输出把红变绿。若出现 override 未列出的门码，停止并报告，不自行扩例外。

## 唯一业务目标

实现 `ledger_write_tx.py`（`ledger/io`）与 `ledger_time_view.py` 的纯域契约，并让 `grant.revoke` 经中央门禁完成同一次锁内决定：

1. 业务前件、幂等/后缀判定、盖章、物理追加、可见性结果引用同一 `WriteView` 与同一时钟读。
2. 物理后缀只交中央策略；业务回调不得访问或修改 physical history。
3. `entrypoint_id`、策略、允许事件类型与角色由中央登记表绑定，调用方不能自选宽松策略。
4. 物理尾 CAS 不削弱；锁外预期头与锁内实测尾分开。
5. 每个事件落盘后更新会话尾与可见前缀；本批单事件样例也必须为后续多事件续步保留正确接口。
6. 结果至少区分 `appended_visible`、`appended_hidden`、`replayed_visible`、`deferred_hidden`、`conflict`、`rejected`。
7. 锁内禁止普通文件 IO、全树扫描、子进程、投影应用；只允许原始账本/HEAD/段写与必要提交复核。
8. 普通事件物理提交仍由 `ledger_store.py` 独占；`_ledger_recover.py` 保持恢复专用，本批不改。

## 预期写集（影响面，不是允许列表）

| 路径 | 用途 | 预算 |
|---|---|---:|
| `src/codist/ledger_write_tx.py`（新增） | `WriteTxSession`、入口登记、锁内编排、后缀策略与结果 | ≤400 |
| `src/codist/ledger_time_view.py` | 冻结 `WriteView`、`SuffixPolicy`、`WritePlan`、`WriteOutcome` 与纯函数 | ≤400 |
| `src/codist/ledger_store.py` | 原始提交所有权、`write_tx` 门面、拒绝已迁移生产入口的裸写 | ≤423，净增≤0 |
| `src/codist/grant.py` | `grant.revoke` 迁移到中央门禁 | ≤400 |
| `tests/test_ledger_write_tx.py`（新增） | 中央四场景、并发、CAS、时间与旧调用拒写 | 不限 |
| `tests/test_ledger_time_view.py` | 纯域契约、真实入口矩阵与 AST/写点登记 | 不限 |
| `tests/test_m10_grant.py` | grant revoke 纵向正反例与旧 CLI 语义 | 不限 |

禁止写集仍为 `ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`dispatch/**`、`run/**`、`.codist/**`、`.git/**`、`docs/claude/**`，以及 `clock.py`、`arch_clock.py`、`arch_cas.py`、`channel_adapter.py`、`process_tree.py`。

若实现必须越出上表，先停止并返回 `propose_pending`，由督导核理由、scope/权限/架构门后另行裁决；不得 silently 扩包。

## grant.revoke 必须保持与必须修复

### 保持

- 非法 grant_id、空 reason、无 capability、非 supervisor、找不到可见 grant 的现有错误语义。
- 已可见重复撤销的现有 `E_GRANT_REVOKED` 行为。
- 旧授权串/十进制/因果引用的历史投影语义不变。
- 现有 CLI JSON 输出形状与退出码语义不因内部事务结果类型而破坏。

### 修复

- 同截止点隐藏同键撤销：零追加、不得报告“可见撤销成功”；返回明确 deferred/non-success，并保证后续 tick/冷启动可重放。
- 隐藏冲突、两个隐藏同写、同键异义：零追加并拒绝，不能因物理尾存在而误放行。
- 准备期物理头推进：锁内 CAS 拒绝，不能覆盖新事实。
- 生效后显式 at：在读钟前拒绝；生效前兼容旧显式 at。
- 同锁只读一次时钟；业务判定只读可见前缀。
- 已迁移的 `grant.revoked` 不得再经公共 `Ledger.append` 直接写；旧测试种子只能使用显式测试缝/私有原始提交，并有 AST 证据证明生产代码无此旁路。

## 必须证明

1. 中央四场景：可见追加、可见重放、隐藏同写 defer、隐藏冲突 reject；另覆盖两个隐藏同写与同键异义。
2. 并发物理头推进、锁外预期头、锁内实测尾与 CAS。
3. 生效前后显式 at、单次读钟、历史倒序/未来屏障、隐藏 grant 不可撤销。
4. `grant.revoke` 真实纵向样例：可见成功、可见重复旧错、隐藏重试零追加、隐藏冲突拒绝、旧链回放。
5. 旧调用拒写与生产 AST 零旁路；测试夹具不得成为生产可用后门。
6. `tests.test_ledger_write_tx`、`tests.test_ledger_time_view`、`tests.test_m10_grant` 全绿；C-02–C-08 原命令全绿。
7. `arch check` 的未映射事实与 seq 2157 override 同时留证；`arch_ratchet check`、`rules check`、`git diff --check` 实跑并记录真实退出码。
8. 行数、LF、单函数、零新增分号、实际写集与受保护对象零漂移审计。

## 证据与止损

- 原始 stdout/stderr 落当前运行目录；收据记录命令、退出码、SHA-256 与 `reused_from`（如有）。
- 先保存真实红测，再实现，再保存同断言绿测；不得用导入/夹具错误冒充红测。
- 不跑全量 `unittest discover`，不请求 HostReview，不写 canonical report/review request/review result，不写 Git，不推进 Batch 2 或 T02。
- 若 400/423 行预算内无法完成、需要新事件类型、需要改 ARCH/图纸/通道配置、需要绕过行为门禁，或 override 外门码出现，立即停止并返回 `propose_pending`。
