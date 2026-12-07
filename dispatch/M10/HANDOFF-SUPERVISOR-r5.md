# 督导交接 r5 → step-5/xhigh（2026-12-06）

> 本班职责：继续完成 DRW-0064/T01 → T02，再回到 DRW-0059/T02/T03 与 M10B 干净收口。本文不是 PRD/ARCH/图纸权威；权威仍是已注册机器块与账本。
> 前任会话：`session-a3a42964-c8c9-46fd-88f1-fbd0966e5dab`。继任会话：`session-e124833d-e26f-4f3f-a0eb-463e16eca336`，普通本地 DSH 根会话，`provider=step`、`model=step-5`、`reasoningEffort=xhigh`。
> 操作员要求：本轮第二次调查结束后直接交接，不再由前任继续 T01 修复循环。

## 1. 一句话现状

**DRW-0064/T01 rev3 的 r21 修复已完成并官方结束，但尚未正式验收；r20 官方 HostReview 仍是 fail。第二次独立调查已完成，结论为 NO-GO，见 §2。T01/T02 均未 `task.accepted`，因此逐任务 GitHub 同步尚未完成。M10B 尚未收口。**

## 2. 第二次独立调查结论

**结论：NO-GO。现在不要直接跑官方 HostReview，也不要派 r22。**

- 调查 worker：Claude Code `claude-fable-5-2/high`，session `02a4b004-da2f-43b6-90d9-44a4f44a0c59`，`subtype=success`、`is_error=false`、`permission_denials=[]`、`subagent_stats.spawned=0`、stderr 空。
- 报告：[`investigation-t01-repair-recurrence.md`](investigation-t01-repair-recurrence.md)，505 行 / 43,903 B，SHA-256 `645aa35040f350765ad8178c04dc491fcddf9afa152bb76e486f755d1fd34307`。
- r8–r21 共 90 条正式 finding，baseline 轮每轮 5–10 条、P1 3–7 条，没有收敛趋势。根因不是单条修不住，而是 T01 把盖章收归写者后，**门时、可见/物理视图、幂等查重仍散在 15 个模块 60 多处调用点各自手写**；r21 仍能读出同族反例。
- 关键补强（K1–K3）：把 `gate_time` 升级为锁内事务视图，一次给出“门时、可见前缀、物理历史”；把物理后缀处理推广为所有写入口共用的三分法（无关放行 / 同键事实零追加延后 / 相关事实否决）；把完工判据改为“写入口登记表 × 时序条件矩阵”。
- r21 已证实/高概率残留：AST 门仍有五种漏报；38 项更广兼容失败未归因；`task.activated` / `task.completed` / `task.accepted` 重入可能被判漂移或重复跑门禁；四个 supervisor 子命令遇无时区记录可能退出 3 无错误码。
- 推荐方案 A：在现有模块内补 `classify_suffix`、`Ledger.gate_view`、统一 `_verify_no_drift_check`，并新增写入口登记表与矩阵测试。方案 B（拆任务/升图）仅作止损后路。
- 止损：方案 A 完成、矩阵与 C-01–C-08 全绿、D-1–D-3 裁决后，**只跑一次官方 HostReview**；若 T1/B/C 族仍落在已覆盖入口，转方案 B 请操作员决定升图，不再逐条开修复轮。

## 3. 权威状态快照

| 对象 | 交接时事实 |
|---|---|
| 账本 | `ledger verify --full` 退出 0；head **seq 2000**（官方 `supervisor.handover`，warm，epoch 1→2，前任→继任） |
| PRD | `PRD-0001 rev53`，seq 1890；REQ-210 / AC-236 是当前 T01 权威 |
| ARCH | `ARCH-0001 rev75`，seq 1903；rev75 只修存量棘轮锚与标题，不改本图契约 |
| 计划 | plan **rev42**，seq 1906；M10C 已提前到 M10A 之后、M10B 之前 |
| 活动图 | `DRW-0064 rev3`，drawing_hash `0cdecadad4c0db5e3f587c64d4984e543b37451701d8f82b738fcc4f18a50cf2` |
| 当前任务 | `DRW-0064/T01`，尚未受理 |
| `codist next` | `stage=dispatch`，建议派工 DRW-0064/T01；阻塞仅缺 `task.completed/task.accepted` |
| Git | 本地 `main` 与 `origin/main` 均为 `2246982d25847e6772893d561e75bcba52f85963`；工作树大量未提交 WIP |
| GitHub | 远端 public 仓 `zwc90418/Codist`；T01/T02 验收同步均未完成 |

## 4. r1–r21  Chronology（为什么修了这么多）

1. **r1–r5：契约与环境问题叠加。** 旧恢复测试要求未来后缀提前可见、`commit_time` 越界推高，与 REQ-210/AC-236 冲突；另有 TEMP ACL、helper 落在 `dispatch/**` 禁写树、CRLF/LF 造成 diff 超 1MiB 等问题。
2. **r5 后第一次关键调查。** Claude Code `claude-fable-5-2/high` 只读调查产出 [`investigation-t01-time-contract-concurrency.md`](investigation-t01-time-contract-concurrency.md)。它发现 `commit_time` 同时承担“盖章时间”和“物理后缀冲突探测”，改成恒等后后者失效。r6 据此增加物理后缀否决层、锁内 `gate_time`、严格无时区契约与结构化错误兼容。
3. **r8–r21：官方 HostReview 逐轮发现独立边界。** 包括锁内到期、隐藏物理事件、幂等查重、AST 漏项、check/confirm 口径、adhoc 恢复、职责归属等。每轮 3–7 项，并非同一个 bug 原样重复；但“可见前缀 + 锁内有效时刻”同族问题反复出现，说明一次调查没有完全止住复发。
4. **r21 已完成。** F-01–F-07 定向测试均由红转绿，C-02–C-08 通过，C-01 按契约保留预期 red；`denylist.json` 为 `changes=[]`、`errors=[]`。记录见 [`repair-r21.md`](../DRW-0064/T01/repair-r21.md)。
5. **第二次调查已启动。** 题面 [`investigation-t01-repair-recurrence-prompt.md`](investigation-t01-repair-recurrence-prompt.md)，专门判断 r8–r21 是否有共同机制未修死、r21 是否可直接送官方 HostReview。操作员要求本轮调查后直接交接。

## 5. 当前制品与“不要误用”的旧包

| 制品 | 状态 / 用法 |
|---|---|
| [`repair-r21.md`](../DRW-0064/T01/repair-r21.md) | r21 已完成，dispatch `D-83a8960bc7d94743b3bf53132608f86c`，run `f135b9bc945c486fb0b05d8ffe2a8de5` |
| [`reviews/D-ed29804bf44247d98f73145ca9d423f8.json`](../../reviews/D-ed29804bf44247d98f73145ca9d423f8.json) | r20 官方 HostReview，fail：P1=3/P2=3/P3=1；不是 r21 的评审 |
| [`code-bundle.json`](../DRW-0064/T01/code-bundle.json) / [`task.diff`](../DRW-0064/T01/task.diff) | 仍是 r20 基线，**对 r21 已过期**，不得直接送审 |
| `.tmp/rebuild-t01-bundle.py` | 重建 24 路径累计 bundle 的受控脚本；运行前先读脚本与当前写集 |
| `.tmp/run-host-review-round.py` | 官方 `HostReview.process_request` 入口；用法 `python .tmp/run-host-review-round.py DRW-0064/T01 <dispatch_id> <run_id> 1` |
| `.tmp/run-normalized-astra-review*.py` | 已废止；最终评审只走官方 HostReview |
| `run/investigation-t01-repair-recurrence.json` / `.err` | 第二次调查终态与 stderr；报告正文以 Markdown 文件为准 |

## 6. 下一任唯一动作（调查已判 NO-GO）

1. 先验 `run/supervisor/wake_packet.json` 的 SHA-256；**收不到或校验不过就不要动**。若不存在，按交接书与账本事实继续。
2. 读 §2 调查结论与 [`adjudication-r6.md`](../DRW-0064/T01/adjudication-r6.md)、[`adjudication-r21.md`](../DRW-0064/T01/adjudication-r21.md)，复述 NO-GO、当前任务、授权与 GitHub 规则。
3. **先裁决 D-1–D-3，不派 r22、不跑 HostReview：** D-1=AST 门改“源点封闭”登记；D-2=F/K 族是否移出 T01；D-3=38 项兼容失败对 `2246982d` 基线分类。裁决写入新 adjudication，并同步 guidance。
4. 按方案 A 派一次有界结构补救：`classify_suffix` + `Ledger.gate_view` + 统一漂移检查 + 写入口登记表/矩阵测试。先补矩阵与重入用例，确认 r21 代码上先红，再改生产代码。
5. 方案 A 的 C-01–C-08、矩阵、兼容归因与行数门全绿后，**只跑一次官方 HostReview**；按调查 §9.3 的止损表处理，不再逐条开修复轮。
6. 正式 pass 后按官方生命周期完成 `task.completed → reviewing → accepted`；随后**立即**执行 §7 的 GitHub 同步，再开 T02。
7. T01 验收后恢复 `.codist/agents.json` 到**本任务开始前的 native codex-first / agy-second 工作树状态**，不是恢复到 HEAD；临时 `custom-cli` 路由不得提交。

## 7. GitHub 同步规则（每班必须复述）

每个任务正式 `task.accepted` 后，**立即**：

1. 只暂存本任务精确文件，排除 `run/`、`docs/claude/`、`.gitignore` 忽略项与他人 WIP；
2. 提交 → push → 向 `main` 开 PR → merge；
3. `git fetch origin && git switch main && git merge --ff-only origin/main`；
4. 确认本地 `main` 与 `origin/main` 同一 SHA，才可开下一任务；未完成不得收口。

远端 public，`gh` CLI 不在本机；可用 Git 凭据 + GitHub REST API。凭据不得写进仓库、提示词、日志或账本。当前 T01/T02 都还没有满足这条规则。

## 8. 授权与四禁区

操作员无人值守授权随督导职责转授，范围不变；详见 [`operator-authorizations.md`](operator-authorizations.md)。四禁区不转授、不扩张：

1. 实质性 PRD 需求调整 / PRD 代签；
2. ARCH 根本变更（删改 ADR、层、层间边、技术选型）；
3. 缩范围、豁免 P2、调整 REQ-39 预算上限；
4. 第二次 `argue` 导致 `BLOCK_VERDICT_CONFLICT`。

同一任务修 ≥2 次仍不收敛且非 worker 代码质量，必须先派独立调查；不得继续盲修。累计修复轮数偏多、每轮仍有新同族 finding、问题数量不收敛或出现方案漂移迹象时，也要主动评估并增派独立调查，不要等再次失败才调查。调查结论是建议，督导须结合现状裁决并留痕。

## 9. 通道与运行方式

| 用途 | 当前口径 |
|---|---|
| 施工 worker | codex `gpt-6.2-sol/high`；因 Windows TEMP ACL，T01 临时走 `custom-cli` + `--sandbox danger-full-access` |
| 评审 | 仅 codex `gpt-6.2-astra/high`；T01 最终走官方 HostReview |
| 独立调查 | 首选 agy `gemini-4-carbon-high/high`；次选 Claude Code `claude-fable-5-2/high` 只读后备（agy 不可用、额度耗尽、启动失败或结论不足时启用） |
| 长任务 | 受管后台 job，起完立即结束回合等通知；禁止 `job_output(wait=true)` / `Start-Sleep` 轮询 |
| 督导进程 | 只用受管后台 `scripts/supervisor_watch.py`；本会话有既有租约，使用 `.tmp/run-supervisor-with-lease.py` 温启动 |
| CLI 带租约 | `.tmp/run-codist-cli-with-lease.py <module> ...`；lease key 只读入内存，绝不打印/落盘 |

## 10. 本班踩过的坑（继任必须避开）

1. **TEMP ACL：** codex `workspace-write` 下 `TemporaryDirectory` 仍会 `PermissionError/WinError 5`；不要改 `channel_adapter.py` 求绿，按临时路由与真实宿主复跑兜底。
2. **diff 超限：** CRLF/LF 噪声曾把 1.2MB diff 送入 codex 1MiB 限制；24 路径已归一化，后续不得重新引入行尾噪声。
3. **陈旧 `ready_to_accept`：** 主督导曾反复报 `no @2 report binds this dispatch and task`。恢复用官方 `worker.prepare + supervisor_wake.start_dispatch`，结束后用 `.tmp/end-dispatch-from-envelope.py` 在 `store.locked()` 内官方 `dispatch.end`。
4. **不要手改账本/注册表/图纸机器块/正式评审报告。** 状态只能由工具从事件派生。
5. **不要跑全量 `unittest discover`。** 按图纸 C-01–C-08、定向与相关兼容套件跑；HEAD 既有红用基线逐名比对。
6. **行数硬顶：** 封顶 400 行文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。
7. **生效边界：** 真实 `drawing.activated(DRW-0064 rev1)` seq **1898**；不得加测试 force 后门。
8. **T01 禁改：** `clock.py`、`arch_clock.py`、`arch_cas.py`、`channel_adapter.py`、`process_tree.py`。
9. **helper 路径：** 生效后只用 `scripts/ledger_task_event.py`；旧 `dispatch/M9/ledger_task_event.py` 仅历史。
10. **官方评审协议：** r21 后旧 bundle/review request 均过期；先重建再审查，不把 r20 fail 当 r21 结果。

## 11. M10B 后续（T01/T02 完成后）

- `DRW-0058` 已关图（seq 1711）；`DRW-0056` 已关图。
- `DRW-0059 rev4`：T01/T04 已受理；**T02 尚未受理**，T03 未派；T05/T06 已 superseded 给 DRW-0061→0062→0063→0064 链。
- 回到 M10B 后先按 `codist next` 与账本恢复 `DRW-0059/T02`，再 T03、关图、ARCH 模块转正、教学增量、清债与 `closure check/confirm`。
- `docs/teaching/M10B.json` 仍缺；L4 清债必须逐条处置，禁止批量顺延。
- M10B 任何任务 accepted 后同样立即执行 §7 GitHub 同步。

## 12. 交接纪律

继任督导必须先：

1. 从账本与交接书读回事实；
2. 复述：当前任务、第二次调查 GO/NO-GO、r21 状态、授权与四禁区、评审/调查通道、临时 worker 路由、GitHub 同步规则与尚未完成的同步；
3. 等待前任核对确认；
4. 收到「按进度推进」后才开始动作。

在前任确认前，继任者只读，不派工、不受理、不改生产代码/测试、不写 Git。

**官方交接已完成：** `supervisor.handover seq=2000`，mode=`warm`，epoch 1→2，from=`session-a3a42964-c8c9-46fd-88f1-fbd0966e5dab`，to=`session-e124833d-e26f-4f3f-a0eb-463e16eca336`，dangling=0。继任复述已由前任核对，随后发送「按进度推进」。
