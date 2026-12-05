STATUS: done

# DRW-0025/T05 · R2 施工回执

## 结论

- AC-200/c1：机器督导写真实派发生命周期。终态核对门禁输出、禁写集审计、提交收据和同派发 @2 字节；无对应派发、无报告、报告或门禁输出被改均拒绝自动验收。热路径按 tick 推进 completed → reviewing → accepted，下一任务另行激活、派发。仅首次进入 reviewing 落 review.requested，不发起新的评审通道调用，也不调用 Agent 督导。
- AC-200/c2–c3：三种待处理终态、软预算、返工、影响当前任务的风险 note、close 分支发布 wake_packet；无关 note 不触发。Pull 监听文件，DSH Push 失败只记 ops.jsonl 并保留 Pull；非 DSH 不尝试 Push。软预算不主动回收在途树。
- AC-200/c4：按 worker 最后活动判静默，持有进程树所有权的 runner 回收后才准换组。优先组静默 299s 不回收、300s 回收，下一派发选次优组；连续两次静默唤醒，不记业务轮次。回收错误分流为现有 E_SUPERVISOR_WAKE_INVALID。

## 生产者接口（文件名 / 函数 / 为什么必须改）

| 文件 | 函数 / 类型 | 必须修改的生产接缝 |
|---|---|---|
| src/codist/dispatch.py、src/codist/supervisor.py、src/codist/supervisor_wake.py | Runner.as_payload、SupervisorCli._run、start_dispatch / WakeService._poll | 一次机器派发真实写 requested / started，收尾写 ended；启动前固定实际提示词路径和 SHA-256，增量拼入 task_guidance。 |
| src/codist/worker.py | prepare / execute_prepared、_round_report、gate_receipts | worker 读取真实已验证派发，不写账本；核对同派发 @2 和门禁结果，生产审计、提交收据、终态信封。 |
| src/codist/worker_notifier.py | DoneEnvelope、deliver、declared_pause | 发布端写 dispatch_id、run_id；有同派发 @2 就写仓库相对 report_path，否则 null 加 notes 原因。绑定审计、收据和报告的实际字节哈希。 |
| src/codist/worker_receipt.py | code_receipt | 用真实 requested / started、实际结束时刻和报告字节生成提交收据；消费时由原提交验证器与真实 ended 对照，不伪造账本事件。 |
| src/codist/supervisor_reconcile.py、src/codist/supervisor_loop.py | parse_done_envelope、fold_dispatch_states、_reconcile_startup | 冷热路径共用严格信封解析；按 dispatch_id 对账，run_id 只用来定位并核对该次信封。机器派发缺在途文件仍可凭已验证的 runner 绑定找回信封。 |
| src/codist/process_tree.py | TreeControl、reclaim_if_stalled、run_process | 将运行中取消交给 Windows Job / Linux 树属主，不按未绑定的 PID 强杀、不用启动时固定超时代替静默检测。 |

映射键为 **`dispatch.requested.payload.runner.run_id`**，`dispatch.started.payload.runner.run_id` 复证；两条 runner dict 同时含 `group_id`。账本关联与幂等键仍是 `dispatch_id`。三种派发事件均无独立 `run_id` 字段，`dispatch.ended` 的 excerpt 也不写 `run_id`。未改 `ledger_shapes.py` / `ledger_core.py` 或错误码表。离线测试由真实机器派发路径生产事件，未在测试里伪造派发事实。

## 证据

六步按已注册图纸的 `steps[].run.cmd` 执行。`py` 无可发现解释器；使用 Python 3.12.14 `-X utf8` 展开 `{python}`。Windows 沙箱下 `TEMP` / `TMP` 指向工作区，配置写入测试只操作临时根。

| 步 | 证据（相对本目录） | 退出 | SHA-256 |
|---|---|---:|---|
| C-01 | `run/01-C-01.out` | 1（预期） | `380bdcf900e5127a7bf16213a5b4cdad75d55f3598b9bd1587d4ad512295858b` |
| C-02 | `run/02-C-02.out` | 0 | `662914e05bfd98d674940640e97c87b3eccea18a7c09cd6cbe864f773db656b7` |
| C-03 | `run/03-C-03.out` | 0 | `3ff4f995461c61255d464d560c383207f59f54ebe0f9ad24cb5405e12215fa05` |
| C-04 | `run/04-C-04.out` | 0 | `89b813ba91e00dbafc0f2bae3b7d4e3391462b09fc269df9d5f8e487092af6d3` |
| C-05 | `run/05-C-05.out` | 0 | `d5a7d4ed41e0ec309315f87466583b0b95337c9202f553e39c190841ac3ddd17` |
| C-06 | `run/06-C-06.out` | 0 | `37ee14b0d6d6b0e61aae845af5812f06cf2a65da20b70ff9f25b54fcdfe4a1fa` |

- C-01 在未实现 supervisor_wake 时已跑到断言：缺 `dispatch.started` → `AssertionError`，不是 ImportError。实现后同名目标 C-02 全链通过。
- `run/07-targeted.out`：37 项通过；SHA-256 `ea268c8ddef610b7379f9fc2147cc33c210e137ca0d9897439c6c92902065aeb`。
- `run/08-arch-check.out`：退出 0；仅 planned materialized 与既有预算未校准告警；SHA-256 `c5b72f2a8d9dcac301bc3146e51501536239841c6e142c9253b1824da9763e90`。
- `run/09-producer-regressions.out`：54 项通过（worker、信封、收据和通道适配器）；SHA-256 `574609c95f2d4991f8cbb7b791a733d94afebbb0e9aa00e9208664c242947a37`。

## 未做 / 已知残留

- 按任务合同未发起外部评审、未跑全量或 full drawing check；未操作真实 DSH 会话、配置或服务，未写仓库账本。Git 未暂存、未提交。
- 保留 T06 的 kill / extend 与值班熔断、M9-PUSH-CODEX-AGY、ARCH planned 转正边界。c4 证明本地进程树回收；DSH 远端会话不是本地树成员，未证实远端终止时暂停而不并发重派。
- 本轮是已注册图纸施工，不重新裁定 M2 待办、已注册图纸、PRD、ARCH 或旧码表欠账。

## 评审 R1 处置

按评审顺序修复 5 项 P1、2 项 P2，未发起自评审。

| Finding | 处置 | 证据文件 |
|---|---|---|
| P1-1 门禁结果自证 | 已修：督导复跑注册命令并记录实际退出码与输出；worker 自报为 0 而实跑为 7 时唤醒，不推进任务。 | run/22-gate-rerun.out |
| P1-2 冷启动迟到信封 | 已修：无本地持有进程时仍扫描信箱；启动首 tick 未见信封，第二个 tick 收到后补登记终态并推进首个合法动作。 | run/23-late-envelope.out |
| P1-3 DSH 未确认终止 | 已修：不登记或探测督导 PID 作为远端证据；未确认时写 remote_unconfirmed 并禁止重派，收到绑定信封后才登记终态。 | run/24-remote-unconfirmed.out |
| P1-4 无关风险 note | 已修：区分验证通过的账本追加与禁写文件篡改；两次快照间追加无关风险 note 后 worker 正常完工并通过验收。 | run/25-unrelated-note.out |
| P1-5 暂停失去静默监督 | 已修：软预算暂停后仍监督已持有进程，静默满 300 秒回收；冷却落账，解除暂停后派次优组。 | run/26-paused-stall.out |
| P2-1 旧通道超时 | 已修：缺省时以执行器默认超时登记 dispatch.requested，不改账本字段形状。 | run/27-legacy-timeout.out |
| P2-2 失败报告分流 | 已修：合法 fail 报告先进入 repair 分支，wake 保留任务目标、阻断原因和报告路径。 | run/28-failed-review.out |

- 评审债基线由实际 38 条更新为 39 条（26 条已清、13 条未清）；ARCH rev38 已在基线，新增 rev39，占位债顺序与 review_debt.outstanding('.') 一致。
- 三条指定验收均退出 0：run/29-targeted.out 的两组测试分别通过 39、58 项；run/30-arch-check.out 仅留既有预算未校准告警。py 在当前沙箱找不到已注册解释器，等价直用 Python 3.12.14 -X utf8。

## 评审 R2 处置

按裁定 R4 逐条修复 2 项 P1、1 项 P2，未发起自评审（由督导侧执行）。`src/codist/supervisor_wake.py` 维持 397 行（≤400 行上限）。

| Finding | 处置 | 证据文件 | SHA-256 |
|---|---|---|---|
| P1-1 红步骤不复跑、仅核验历史失败证据 | 已修：验收阶段仅复跑 green 步骤（`expect_exit=0` 且非 `intent=red`）；red 步骤不复跑，改为核验 `dispatch/<target>/run/*.out` 存在、SHA-256 与 `report.md`/`gates.log`（及 worker receipt）记录一致、退出码匹配非零期望，且 mtime 早于本任务实现落盘时间。缺证据/哈希不符/mtime 晚于实现时唤醒 `red_evidence_missing`，不推进。新增同命令 red+green 通过与三类缺漏/伪造负例，保留 green 实跑非零唤醒用例。 | `run/31-red-green.out` | `ab4f867688429eead56be8f531d2a021d9eeebc9bba466dcbe922242cc644420` |
| P1-2 账本漂移按任务相关事实判定 | 已修：将 `_verify_no_drift` 从“全账本头比对”收窄为与本任务相关的事实变化：允许 `note.recorded`（任意 `affects_current`）、`note.closed`、`arch.registered`、`review.*` 及其他任务事件；拒绝本任务 `task.*`、本 `dispatch_id`/本任务 `dispatch.*`、本任务 `proposal.*`、活动图纸 pin 变化，并在提交前锁内复核受审信封/收据/报告字节哈希。补验收期追加无关 note 推进到 `accept` 与追加本任务 `task.blocked`/篡改收据字节即暂停用例。 | `run/32-drift-stall.out` | `5a7dc19342747628ffbe04f38651c2f6af8aff8da0be7567d1a80358a54eb3e5` |
| P2-1 连续静默阈值持久化 | 已修：连续静默计数原子持久化到 `run/supervisor/stall.json`（`codist/supervisor-stall@1`），按目标任务读回并在正常完结时归零；暂停退出并新建 `WakeService` 恢复后接着计数。补三组通道配置下首组软预算暂停后静默回收→停机重启→次组再静默直接唤醒 `E_PROGRESS_STALE` 且不派第三组用例。 | `run/32-drift-stall.out` | `5a7dc19342747628ffbe04f38651c2f6af8aff8da0be7567d1a80358a54eb3e5` |

- 验收回归 `py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop` 退出 0（32 项通过）：`run/33-targeted.out`，SHA-256 `2f3e5d15391e30216f964e8049d82ddfb5d520f657bc0a3527ca79acf64e85d`。
- 架构检查 `py -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出 0（仅留既有预算未校准告警）：`run/34-arch-check.out`，SHA-256 `b73a4fb73a651629b127462b3c936238ab40325e628f6a78d44ea2af7d439ac3`。
- 上述四条命令均已由工具追加至 `run/gates.log`（前缀 `t05-r4`）。

## 评审 R3 处置

按裁定 R5 精确修复 2 项 P1，未扩大改动面，未发起自评审（由督导侧执行）。`src/codist/supervisor_wake.py` 维持 399 行（≤400 行上限）。

| Finding | 处置 | 证据文件 | SHA-256 |
|---|---|---|---|
| P1-1 red 证据核对 `.out` 顶部 `actual_exit` 且拒收 0 | 已修：新增 `_out_actual_exit` 解析 red 证据 `.out` 顶部（空行前）唯一 `actual_exit:` 整数；`_verify_red_evidence` 核对 `.out` 的 `actual_exit` 与 `report.md`/`gates.log`/收据及非零 `expect_exit` 三方一致，且 `actual_exit == 0` 或缺失/重复一律拒收并唤醒 `red_evidence_missing`；`_parse_red_records` 同时回查 `report.md` 指向文件在 `gates.log` 中的退出码记录。补 `.out` 写 `actual_exit: 0`、全记录写 0、`.out` 与记录矛盾（`2` vs `1`）、缺 `actual_exit` 四类负例。 | `run/35-red-actual-exit.out` | `9f9d8b3c685d69b3ce0afc26f1d0fc295c10e8f5cfc591025ceed5b424b4ba2d` |
| P1-2 `proposal.*` 回查 `proposal.raised`、`grant.issued` 按 `task` 判归属 | 已修：`_verify_no_drift` 将完整已验账本 `current` 传给 `_is_drift`；`proposal.decided` 等用 `proposal_id` 回查账本内 `proposal.raised` 的 `drawing_id`/`task_id`（无归属或无对应 `proposal.raised` 时 fail-closed），命中本任务即暂停、其他任务放行；`grant.issued` 按自带 `task`（及短任务 ID 的 `scope.drawings`）判归属，其他任务放行、本任务暂停（`grant.revoked` 同步按 `grant_id` 回查 `grant.issued`）。补本任务 `proposal.decided`/`grant.issued` 暂停与其他任务 `grant.issued`/`proposal.decided` 放行用例。 | `run/36-drift-proposal-grant.out` | `d7adb59a2357daa9bcdad1fb7975023fef01877e7bc5ede3c91ceae1db1dfa20` |

- 验收回归 `py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop` 退出 0（33 项通过）：`run/37-targeted.out`，SHA-256 `7947746306a75d6a4896bd17ac0ab0a8a03926929e40942a10cbb3f3849eb299`。
- 架构检查 `py -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出 0（仅留既有预算未校准告警）：`run/38-arch-check.out`，SHA-256 `2862fc42b0100eb26d68e011fdcb2e50158f6833879091454891f6ec499d7a85`。
- 上述四条命令均已由工具追加至 `run/gates.log`（前缀 `t05-r5`）。

## 评审 R4 处置

按裁定 R6 精确补齐 P1-1 最后两个缺口，未扩大改动面，未发起自评审（由督导侧执行）。`src/codist/supervisor_wake.py` 维持 400 行（≤400 行上限）。

| Finding | 处置 | 证据文件 | SHA-256 |
|---|---|---|---|
| P1-1（缺口 1：四方必须齐） | 已修：`_parse_red_records` 分开返回 `report_recs` 与 `log_recs`（跳过 `gates.log` 中的 `ANNOTATION` / 空前缀行）；`_verify_red_evidence` 强制要求四方各自存在且逐一对齐——`.out` 的 `actual_exit`、`report.md` 对应行、`gates.log` 调用行、worker 收据条目（禁止 `None` 跳过，且核对 `cmd`/`exit_code`/`output_sha256`），任一缺失或不等即唤醒 `red_evidence_missing` 且不推进任务。补缺 `gates.log` 行（`no_gates_log_line`）、缺 `report.md` 行（`no_report_row`）、缺收据条目（`no_receipt_gate`）负例。 | `run/39-red-four-way.out` | `ee391d2a44c4704a7404cd2ab475c814f358236509b8068802e56001111912ad` |
| P1-1（缺口 2：`actual_exit` 唯一性） | 已修：`_out_actual_exit` 对 `.out` 头部（空行前）每一处匹配 `actual_exit\s*:`（不区分大小写）的行均计入出现次数（解析失败记 `None` 同样计为一处），出现次数不为 1 一律返回 `None` 拒收。补 `actual_exit: 1` 与 `actual_exit: invalid` 并存（`dup_actual_exit_invalid`）负例。 | `run/39-red-four-way.out` | `ee391d2a44c4704a7404cd2ab475c814f358236509b8068802e56001111912ad` |

- 验收回归 `py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop` 退出 0（33 项通过）：`run/40-targeted.out`，SHA-256 `5bd4a60b74241698d0a5651c0849b0bf8e7a35a098b607627cc0fa362a6bddc5`。
- 架构检查 `py -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出 0（仅留既有预算未校准告警）：`run/41-arch-check.out`，SHA-256 `2862fc42b0100eb26d68e011fdcb2e50158f6833879091454891f6ec499d7a85`。
- 上述三条命令均已由工具追加至 `run/gates.log`（前缀 `t05-r6`）。

- 评审 R5 处置：补同路径异命令反例（`tests.test_supervisor_wake.DirectDispatch.test_red_evidence_same_path_other_command_rejected`），`py -X utf8 -m unittest tests.test_supervisor_wake` 退出 0（24 项通过）：`run/42-supervisor-wake.out`，SHA-256 `6294812676c6c54c5f67af2309fceaa4a7b633be2b26cbdb291aa9568a6bac47`（已由工具追加至 `run/gates.log`，前缀 `t05-r7`）。
