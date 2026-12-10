# DRW-0064/T01 Batch 2 Repair 1 独立只读复审

你是独立 reviewer。只读审查，不修改仓库、不运行测试套件、不启动 nested review、不写 Git。

## 审查对象

- 任务：`DRW-0064/T01` rev3，Batch 2 第一次修复 attempt 28。
- 派工：`D-ad3988b24d784c82a3e87a323ce6b044`。
- run：`887c72dde523488e9e39cbe4ce62fc02`。
- 修复裁决：`dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair1.md`（R-01–R-12）。
- 上一轮独立复审：`dispatch/DRW-0064/T01/batch2-independent-review.md`。
- 本轮收据与完整写集/哈希/证据：`dispatch/DRW-0064/T01/receipt.md` 第十九节。
- 当前实现以工作树为准；不要只看收据自述。

## 已完成的督导复核

- R-01–R-12 定向 12/12、Batch 2 注册事务 24/24、Batch 1 五套件 212/212、受影响 19 套件 290/290、C-02–C-08 全部通过。
- 5 个督导反例探针全部退出 0。其中两个探针脚本自身已有笔误/错误调用面，已由督导修正为真实生产路径后复跑；生产代码未因探针修正而改变。
- 20 个收据源码/测试/快照 SHA-256 与 23 个证据输出 SHA-256 全部匹配。
- 1,109 个受保护对象除官方终态事件导致的 `ledger/HEAD.json`、`ledger/current.jsonl` 前进外，零漂移；账本全量校验通过。
- `arch check` 正本/rev75 继续仅报告 seq 2157/2161 的既定例外；棘轮、规则、`git diff --check` 通过。
- rev43 补档 SHA-256 为 `3f96ff337b4f4c3f7643e2760cc73c32099d4faf0bfb42daca74b4ab8e7e13e6`，与 seq 2023 和当前 plan 投影一致。

## 重点审查

逐条核对 R-01–R-12 是否真正关闭，尤其：

1. Phase A 准备与 Phase B 锁内重算的策略/作者/可信 exec/收据证明绑定是否可被绕过。
2. 所有注册路径是否仍有锁内普通 I/O、完整解析、快照写或投影写。
3. Phase C 是否在投影锁内重读当前可见前缀，旧前缀是否仍能回退新投影。
4. drawing 投影是否对任意可见快照缺失/篡改/冲突/orphan fail-closed；OWNERS 是否真正确定性重建。
5. 普通图纸归档 SHA、PRD 首签快照、图纸请求重放、ARCH 确认时间重放、PRD 重签隐藏重试/CAS、RUN-DEBT 跨日重算是否完整。
6. rev43 补档是否严格绑定事件、digest、pin、计数，且不猜造其它历史版本。

## 督导新增待确认问题

### S-05（疑似 P1）PRD 历史快照严格校验使本仓后续注册被旧漂移阻断

督导只读审计真实账本 54 个 PRD 版本与 250 个图纸版本：

- 所有快照均存在；图纸快照与绑定归档全部通过。
- `prd/PRD-0001.rev29.json` 的 `machine.confirmation.at` 为 `2026-11-09T20:24:09+08:00`，但首注册事件 seq 214 的 `confirmed_at` 为 `2026-11-09T19:37:47+08:00`。
- `prd_registry.verify_snapshot_artifact(..., event_payload=seq214.payload)` 因此返回 `PRD 不可变快照 confirmed_at 与首注册事件不符`。
- 当前 `prd_registry.rebuild_registry_from_events` 会对每个已存在快照（不止 target）执行该严格校验，因此在本仓执行任何新的 PRD 注册/重放都会在 Phase C 被 rev29 阻断。

请判断：这是否为 R-06 引入的真实行为回归？在不得改写历史账本/快照、不得伪造首签事实的前提下，最小且符合 R-06 的修法是什么？督导倾向：registry 是事件投影，严格首签快照校验只用于本次 target 的注册/重放；非 target 历史快照不应成为新注册的输入。请独立评估，勿默认接受督导倾向。

### S-06（疑似 P1/P2）空可见属主集合不能清除陈旧 OWNERS

`ownership.rebuild_owners([], root)` 当前直接返回 `None`，不会删除或清空预先存在的陈旧 `OWNERS.json`。督导临时夹具已复现：传入空 blocks 后陈旧文件字节不变。

请判断这是否违反 R-04“从全部可见已核快照确定性重建、不读取现有 OWNERS 作为输入”；若是，给出正确空集合语义与最小修复建议。

## 输出要求

报告必须包含：

- 首行 `VERDICT: pass` 或 `VERDICT: fail`。
- P0/P1/P2/P3 数量。
- 每个 finding：严重度、唯一编号、`file:line`、可复现条件、实际/期望行为、与 R-01–R-12 或 S-05/S-06 的关系。
- 对 R-01–R-12 的逐项关闭判断；已关闭项简述证据。
- 如 fail，明确哪些是本次修复新引入、哪些是旧问题复现。
- 不得建议放宽门禁、删断言、伪造历史证据或绕过 P0/P1。
