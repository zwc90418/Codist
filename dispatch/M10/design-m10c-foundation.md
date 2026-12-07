# M10C 收敛地基设计裁定（DRW-0064）

> 本班职责：把 Carbon high 调查转成可注册、可派工、可验收的地基图纸。本文件不是 PRD/ARCH 权威；权威仍是 PRD-0001 rev53、ARCH-0001 rev74 与 plan rev41。
> 授权依据：操作员 2026-12-05T11:59-05:00 选择 A，范围仅限 `reqdiscuss/codist/2026-12-05-m10c-convergence.md` §02/§03（谱系止损、锁内单调时间与单一可见账本）。

## 1. 结论

采用调查推荐的 **方案 A：2 个正交串行任务**。

- **T01 = REQ-210 / AC-236**：锁内单调有效时间、唯一可见前缀、九类消费者与全仓时间比较所有权、恢复/历史不变性。一个任务原子交付，避免激活地基后只迁移半套消费者。
- **T02 = REQ-211 / AC-237**：谱系累计、`BLOCK_CODE_TABLE@3`、唯一收件箱项、A/B/C 处置与第二次起结构复盘；依赖 T01 正式验收。
- 新图编号 **DRW-0064**，归属 **M10C**。注册并激活后，按官方路径将 **DRW-0063/T01** 标记为 `task.skipped(kind="superseded", superseded_by="DRW-0064/T01")`；该边同时成为新谱系的真实承接边。
- T01 正式 `task.accepted` 后，先按 `docs/roles/SUPERVISOR.md` §5.1 完成 GitHub 提交、push、PR、合并与同 SHA 核对，再激活 T02。

## 2. 对调查结论的采纳与限定

| 调查建议 | 裁定 |
|---|---|
| 2 任务拆分 | **采纳**。T01 虽宽，但 REQ-210 的写者、九消费者、AST 门与恢复不变性必须同批生效；拆成写侧/读侧会让真实账本在中间态自锁。 |
| 新建 `ledger_time_view.py` / `supervisor_lineage.py` | **采纳**。两者均为 domain 纯模块，零 IO、零墙钟、零 `Path`。 |
| `Ledger` 注入零参时钟对象 | **采纳**。方法名不得使用 `.now/.today/.time`，避开 `arch_clock` 静态封印；默认仍走现有 `clock.utc_now`。 |
| 生效后拒绝显式 `at` | **采纳但收窄实现**：只允许锁内写会话签发的私有令牌在同锁多事件事务中复用；任何外部字符串 `at` 在生效点后均拒绝且零追加。首次 DRW-0064 `drawing.activated` 本身是生效边界事件，可按边界前语义写入；其后一切生产写入立即适用新规则。 |
| 测试用 `force` 绕过生效点 | **不采纳**。测试必须构造含 DRW-0064 `drawing.activated` 的最小真实账本夹具，不能留生产后门。 |
| 九类消费者 + 9 个辅助比较点 | **采纳**。T01 写集按调查表逐一落名；AST 检查覆盖生产 `src/codist/*.py`，只豁免 `ledger_time_view.py`，并用正反例证明不误杀 `time.monotonic()` 与纯日历 `date` 比较。 |
| 恢复投影继续保留 `task_exclusions` 时钟推高 | **拒绝**。T01 先切连续可见前缀，再在可见前缀上做因果折叠；删除 `_timed_events` 与负向证据时间膨胀，`commit_time` 取目标终态在可见前缀中的有效时间。 |
| `task.activated` 增可选 `succeeds` | **采纳**。只加可选字段，不改事件类型；必须全限定 `DRW-xxxx/Txx`，不得引入 `depends_on` 的 accepted 死锁。当前 DRW-0063→DRW-0064 仍用既有 `superseded_by`。 |
| 正式评审失败未入账 | **采纳为 T02 必交付**。在既有 `review.py` 增加正式报告落账入口，并由 `supervisor_bundle` 的已验签完成接缝懒调用；按 `(dispatch_id, review_id, report_sha256)` 幂等。不得信任意磁盘 JSON，也不得把通道瞬断计成正式失败。 |
| M10C 棘轮授权 | **采纳**。依据既有无人值守棘轮授权，由督导代签一条 M10C `ratchet_headroom@1` 常设授权；只作为 `ledger_store.py` / `flow_model.py` 的安全余量，不是行数增长目标。其它已封顶文件必须净增 ≤0。 |
| 旧图禁写模块清单 | **不继承为全局禁区**。DRW-0063 的禁写集只约束那张 repair 图；REQ-210/211 明确要求迁移 worker、review、closure、drawing 等现有接缝。DRW-0064 以自己的精确 `forbidden` 与 `declarations.writes` 为准；四决策禁区不转授、不扩张。 |

## 3. 待办对照

| 来源 | 处置 | 理由 |
|---|---|---|
| DRW-0063 F-01 / B42 | **覆盖** | 连续可见前缀消除打孔；删除负向证据时钟膨胀，根治 commit 被未来异图事件推高。 |
| DRW-0063 F-02 | **覆盖** | T01 更新冷启动边界断言，首次退出码与 in_flight 均须核验。 |
| DRW-0062 F-01/F-02/F-03、DRW-0061 F-01 | **累计保持** | 既有绑定回归全部纳入 T01 测试，不得因时间视图迁移回归。 |
| M10C 草稿 §02 / REQ-211 | **覆盖** | T02 谱系累计与 @3 熔断。 |
| M10C 草稿 §03 / REQ-210 | **覆盖** | T01 单调时间与单一可见账本。 |
| M10C 草稿 §04/§07/§08/§09/§10 | **明确不做** | 任务累计基线、拒裸激活、规模度量、全量测试门、通道生命周期不在本次授权范围。 |
| 既有六条 M10C 需求 | **顺延** | 本图只交付 REQ-210/211 地基。 |
| GitHub 逐任务同步 | **执行** | T01 受理后先同步再派 T02；交班须复述该规则。 |

## 4. T01 实现合同（REQ-210 / AC-236）

### 4.1 写者

1. `Ledger` 接受可注入时钟；同一把 OS 文件锁内先重读并验证前驱链，CAS 不符时零读钟、零追加。
2. 生效点由真实账本中 DRW-0064 首次合法 `drawing.activated` 的 seq 决定；不得由环境变量、测试开关或图纸正文自报生效。
3. 生效后拒绝外部显式字符串 `at`，错误码 `E_FIELD_OUT_OF_RANGE`，零追加。内部同锁事务只允许私有会话令牌，且令牌不可跨锁、跨事务、由调用方构造。
4. 同一持锁事务最多读钟一次；`effective_at=max(clock_read, previous_max_at)` 同时用于授权/租约/豁免时间门和事件盖章。`10:00` 读数、上一条 `10:02`、授权 `10:01` 到期时必须拒绝且零追加。
5. 注册事务、激活、授权、派工、裁决、收口、恢复等生产写链不得在生效后继续传外生 `at`；遗漏一条即视为 T01 未完成。
6. 历史事件原文不改；REQ-87 CAS、轮换、HEAD 与哈希链语义不削弱。

### 4.2 唯一可见前缀

- `visible_prefix(events, t)` 按 seq 计算 `eff(i)=max(at(1..i))`，返回满足 `eff(i)<=t` 的最长连续 `[1..k]`；`eff(i)==t` 可见。
- `now=None` 仅用于明确的全链只读视图，仍返回连续前缀并校验时区；不得把“无时间门”做成另一种打孔过滤。无时区、非法或缺失事件时间统一拒绝，错误码 `E_FIELD_OUT_OF_RANGE`、path `/ledger/at`，不得静默跳过。
- 语义折叠只消费可见前缀；可见头之后的物理后缀只可用于否决终态批准，不得用于解阻、批准或派工。生效后裁决门时取持锁写者的 effective_at，使门时与盖章同点。
- 九类消费者逐一调用唯一模块：supervisor、doctor、worker、next、judge、handover、authority、resume、恢复投影。
- doctor 保留历史逆序与超容差外部未来事件告警；告警不得改写可见性规则。
- AST 门禁止其它生产模块直接比较事件时间与时钟；允许本地单调秒表与纯日历日期比较，测试须有正反例。

### 4.3 历史与恢复不变性

- 对 `at=[10:00,10:02,09:59]`：`t=10:01 -> [1]`，`t=10:02 -> [1,2,3]`。
- 冷启动、常驻 tick、裁决重放必须共用同一可见前缀。
- 在 `t>=max_effective_at` 时，活动图、当前任务、已受理集合、收口摘要与改动前逐字节一致；使用隔离夹具，不直扫真实账本。
- DRW-0061/0062/0063 既有 P1 探针全部复跑；F-01 不得复现。

## 5. T02 实现合同（REQ-211 / AC-237）

1. 以全限定任务键建立确定性并查集；只沿 `superseded_by`、repair 承接、显式 `succeeds` 合并。无关图/无关任务即使同名 `T01` 也严格隔离。
2. 修复轮按真实修复锚点幂等去重；同一次 amend/activation/repair 连写只算一轮。
3. 生效后改图、换组、repair、独立图承接均不清零；仅本谱系 `task.accepted` 清零并解除对应待决项。
4. 正式评审失败 6 次或修复 3 轮先到即熔断；写 `task.blocked(BLOCK_LINEAGE_NONCONVERGENT, block_code_table="BLOCK_CODE_TABLE@3")`，同 epoch 只生成一条收件箱项。
5. 收件箱恰列 A/B/C：A 结构复盘；B 缩范围/拆任务；C 已证 P1 不可达且操作员 `operator.override` 带债。缺一即拒。
6. 第二次及以后复盘题面必须回答致复发层与致复发设计机制，并允许提出冻结写集之外的方案。
7. `@1/@2` 码表与旧记录回放不变；`@3` 可写可读，`@1/@2` 拒绝新码。
8. 正式评审落账必须消费已验签报告/桥收据，按 `(dispatch_id, review_id, report_sha256)` 幂等；无报告、通道失败、未完成轮次不得计正式失败。

## 6. 写集与预算

### T01（精确写集见图纸 `declarations.writes`）

- 新建：`src/codist/ledger_time_view.py`、`tests/test_ledger_time_view.py`。
- 写者与时间门：`ledger_store.py`、`_ledger_recover.py`、`ledger_core.py`、`ledger_codes.py`、`registration_transaction.py`、`drawing_rituals.py`、`activation.py`、`grant.py`、`arch_headroom.py`、`arch_ratchet.py`、`evidence_waiver.py`、`closure.py`、`closure_debt.py`、`drawing.py`、`drawing_relations.py`、`dispatch.py`、`submit.py`、`prd.py`、`review.py`、`review_inputs.py`、`worker_runtime.py`、`supervisor.py`、`supervisor_wake.py`、`supervisor_loop.py`、`supervisor_lease.py`、`supervisor_adhoc.py`。
- 九消费者与比较点：`ledger_query.py`、`ledger_view.py`、`supervisor_recovery_projection.py`、`supervisor_resume.py`、`supervisor_authority.py`、`supervisor_handover.py`、`supervisor_judge.py`、`gate_adjudication.py`、`supervisor_converge.py`、`supervisor_queue.py`、`supervisor_brief.py`、`supervisor_preview.py`、`supervisor_reconcile.py`、`doctor.py`、`worker.py`、`next.py`、`deferred_resume.py`、`flow_model.py`。
- 测试：`tests/test_ledger_time_view.py`、`tests/test_supervisor_recovery_boundaries.py`、`tests/test_supervisor_recovery_projection.py`、`tests/test_supervisor_resume.py`。
- 冻结：`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`dispatch/**`、`.git/**`、`.codist/**`、`src/codist/clock.py`、`src/codist/arch_clock.py`、`src/codist/arch_cas.py`。

### T02（精确写集见图纸 `declarations.writes`）

- 新建：`src/codist/supervisor_lineage.py`、`tests/test_supervisor_lineage.py`。
- 码表/形状：`flow_model.py`、`ledger_shapes.py`、`drawing_codes.py`、`docs/DRAWING-CODES.md`。
- 接线：`supervisor_converge.py`、`supervisor_wake.py`、`supervisor.py`、`supervisor_brief.py`、`worker_prompt.py`、`review.py`、`supervisor_bundle.py`、`scripts/ledger_task_event.py`（由 T01 从旧 dispatch helper 迁出，T02 增加显式承接参数）。
- 测试：`tests/test_supervisor_lineage.py`、`tests/test_supervisor_converge.py`、`tests/test_review.py`、`tests/test_supervisor_bundle.py`（若现有文件不存在，使用最接近的既有测试模块并在派工书点明）。
- 冻结：T01 的 `ledger_time_view.py`、`ledger_store.py`、全部账本/PRD/ARCH/图纸/正式评审文件、`clock.py`。

### 预算纪律

- 新模块各 ≤400 行、单函数 ≤150 行；测试文件无 400 行硬顶。
- 已封顶文件原则上净增 ≤0；`ledger_store.py` 现 422/423、`flow_model.py` 现 413/413，仅这两份可使用 M10C 常设棘轮授权，且必须逐例记账。
- 不得把多语句塞进单行、删断言、改判据或新增豁免来换绿。

## 7. 验收与推进

1. 图纸 `drawing check --stage list` 全绿，写官方 dry-run 与占位评审，注册 DRW-0064。
2. 激活 DRW-0064；superseded DRW-0063/T01；激活 DRW-0064/T01。
3. T01 worker 交付后，督导复跑 AC-236/c1–c4、既有恢复回归、AST 门、全量相关套件与 arch check；独立 astra `@2` P0/P1=0 后才受理。
4. T01 受理后立即按 §5.1 完成 GitHub 同步，再激活 T02。
5. T02 同样评审/验收；两任务均 accepted 后关图，并按事实把 ARCH rev74 的两个 planned 模块转 existing（后续 ARCH 跟版）。
6. 任一任务正式累计 @2 再出新 P1，按 REQ-211 新谱系规则止损；不得再开同模块补丁链。
