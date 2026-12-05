# 独立评审（DRW-0054 rev1 / T01）：常驻督导透传显式重派目标

你是独立评审者，**只读**：不改文件、不写账本、**不跑整测试套件**（耗时且会干扰），需要时可跑题面点名的单条 `unittest`。

## 受审对象

- 合同原文（**以它为准，不以图纸转述为准**）：`prd/PRD-0001.md:2342`（REQ-190）、`prd/PRD-0001.md:6508`（AC-216，含 c1–c5 的 case 命令）；PRD 版本 rev51，hash `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`。
- 图纸：`drawings/DRW-0054.md`（rev1，`drawing_hash 13c1a256a0a416145c3c35c5edc203994b4e57e8a81e533b176292825a8ea4a6`），只看 `tasks[0]`（T01）的 `steps` / `deliverables` / `done_when` / `declarations`。
- worker 回执：`dispatch/DRW-0054/T01/report.md`（`STATUS: done`）。**它只是线索，不是结论**——下面每一条都要你自己在代码里核。
- 本轮改动（report 自述，需核）：`src/codist/supervisor_wake.py:126`（前置安全读取 + 阶段选择）、`:187`（转发目标与匹配行）；`src/codist/supervisor_preview.py:385`；`src/codist/worker.py:199`、`:213`；`src/codist/supervisor_judge.py:271`；新建 `tests/test_m10_dispatch_wiring.py`。

## 只判这三件事

### 一、接线对**真实调用路径**成立（本仓最高频的返工源）

逐条读代码，确认下面每条边都是真的，而不是图纸上的文字：

1. `WakeService._tick`：候选识别发生在**收集已验证事件/facts 之后、close/done/dispatch 阶段分流之前**。删掉这个前置位置（或移到分流之后），`close` 阶段与非 dispatch 阶段就够不着——这正是上一轮 P1 的原形。请指出承载它的具体行。
2. 匹配时用**旧图活动 pin + 现行任务**替换普通分流，但仍走原有未决信号、在飞、终态、单动作、熔断、lease 路径；无候选时**保留**原分流与普通路线一致性拒绝，且**不会**借旧 pin 去派下一里程碑的普通任务。
3. 目标与同一匹配行一路传到真实 `worker.prepare` → `_dispatch_route` → `judge_redispatch` + `guard_dispatch`；常驻路径**不重读清单**、不绕过激活/能力/收敛/冻结；拒绝或漂移时**不探通道、不启动、不回退普通派工**。
4. 清单读取只用 `_read_safe_bytes`，**只有 None 算缺失**；链接、越界、不可读、超限一律拒绝（与缺失可区分）。
5. `worker.prepare` 的显式目标与已选行是**同一次读取的字节**派生的（不是两次读、不是重新解析），且普通 CLI 入口合同未变。

### 二、先红后绿的**机制**（不接受「看着对」）

对图纸 T01 的 12 条 `steps`，重点判下面三条新测试，逐条回答：**删掉/改坏哪一行生产代码，这条用例必须变红**？给出行号与断言；若某个新测试在删掉被它"证明"的生产行后仍然绿，直接记 P1（用例没证明机制）。

- `tests/test_m10_dispatch_wiring.py` 的 `test_resident_redispatch_forwards_target`、`test_resident_redispatch_denial_does_not_launch`、`test_resident_redispatch_rejects_invalid_list`；
- 另判 `C-02…C-11` 这些既有回归是否仍真的覆盖 AC-216 c1–c5（它们不是本轮新写，但要确认没被本轮改动改成空断言）。

同时核：

- 反例场景（删/错开匹配行、匹配但 revision 漂移）是否断言了 `E_FIELD_OUT_OF_RANGE` 原码、零探针、零启动、零新增 `dispatch.requested/started`、且不回退普通派工；
- 每个场景**跨重复 tick 只启动一次**（幂等），不是同一次 tick 内数调用次数。

### 三、写权与尺幅

- 落盘改动是否**只有** `declarations.writes` 的四个源文件 + `created` 的 `tests/test_m10_dispatch_wiring.py`；有没有碰 `ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`supervisor_queue`/`supervisor_budget`/`supervisor.py`/`supervisor_loop.py`/`doctor.py`/`review_channel.py`。
- 行数：`supervisor_wake` 现 400/400（398→400，图纸声明净增 ≤2）、`supervisor_preview` 400/400（+1）、`worker` 452（≤477）、`supervisor_judge` 546/706、新测试 109/110。**超硬顶即 P0**；用净增而非"看起来差不多"判。
- 是否新增事件类型、改队列 schema、造第二份 `current_task`（有则 P0）。

## 已披露限制：**不许重复报**

1. `tests.test_supervisor_wake` 的 2 failures + 1 error 是**既有夹具缺可用评审通道**（backlog K2，已独立复现）。失败 reason 是 `review-model: effective review for worker (code), channels=[]; at least 1 available channel required`，失败点在预检，**不是 T01 引入**，不记 T01 缺陷、不计阻塞。
2. `drawing audit DRW-0054` 的 5 条 `E_CREATED_COVERAGE` 指向 T02 尚未写的三个测试方法，**属预期**（T02 落地后消失）。
3. 本任务只验证**离线接缝**（假通道/注入的 execute），没有启动真实通道或常驻实例；这属于图纸已声明的范围，不要求它证明真实网络行为。
4. 图纸级 review@2 目前是占位（`REVIEW-DEBT`，due 2026-12-30），**不在 T01 受理门内**，不要据此判不通过。
5. `wiring` 的 `negative.error_code` 闭集限制已裁定：`BLOCK_WORKER_DENYLIST` 不进接线负例码，扫描证据在 T02/C-06——本图 T01 不接受这条意见。

## 输出

P0 / P1 / P2 / P3 分级（没有就写「无」），每条给 `文件:行` + 复现要点 + 建议最小修法。**最后一句必须**是 **受理** 或 **暂不受理（列阻塞项）**。阻塞项只列 P0/P1；P2/P3 单列「不阻塞受理」。
