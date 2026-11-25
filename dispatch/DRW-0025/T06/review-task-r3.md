# DRW-0025/T06 只读代码复审（R3）

你是独立只读评审者（`-s read-only`），严禁修改文件、严禁跑测试套件或全量命令，只读源码、图纸、PRD、裁定、测试与证据文件。

## 评审范围与对照权威

1. 施工合同：`drawings/DRW-0025.md` 的 **T06**（6 步、W-07、EP-07、`done_when`、`must_not`、`declarations`）与 `prd/PRD-0001.md` 的 `REQ-176` / `AC-202`（c1/c2/c3/c4）。
2. 督导裁定 R1：`dispatch/DRW-0025/T06/ruling-1.md`（新增授权 `src/codist/supervisor_wake.py` ≤400 行；不授权 `src/codist/channel_adapter.py`）。
3. 上轮复审清单：`dispatch/DRW-0025/T06/codex-r2.md`（原 `P0=0, P1=7, P2=3, P3=0`，共 10 项待逐条核验清零）。
4. 本次改动文件（仅限白名单 4 个文件；`src/codist/channel_adapter.py` 未改动）：
   - `src/codist/supervisor_budget.py`（396 行，domain 层，≤400 行，类成员 ≤24）
   - `src/codist/supervisor_wake.py`（398 行，service 层，≤400 行，类成员 ≤24）
   - `src/codist/supervisor.py`（393 行，cli 层，≤400 行，类成员 ≤24）
   - `tests/test_supervisor_budget.py`（48 项定向全绿；补齐 R2 全部 10 项回归断言与真实闭环）
5. 最新证据文件：`dispatch/DRW-0025/T06/run/01-C-01-red.out`、`25-C-02-r4.out`..`33-arch-check-r4.out` 与 `dispatch/DRW-0025/T06/run/gates.log`。

## 逐条核查 R2 的 10 项 Findings

1. **R2 P1-1（常驻端为预算/c3 唯一回收裁决者，不动 `channel_adapter.py`）**：`start_dispatch` 账本仍记配置 `timeout_s`，对非 DSH 执行器传 `exec_timeout = MAX_BUDGET_SECONDS`，消除启动起算 `timeout_s + grace_s` 过早物理超时；真实子进程闭环测试覆盖 `timeout_s=1, grace_s=1, task_budget_s=20` 在真实墙钟 2.3s 后仍存活且在 `soft_budget` 触发后按 c3 双条件回收。
2. **R2 P1-2（自然完成不再生假软预算包）**：`_advance` 移除完结后二次软预算暂停；新增闭环测试证明「等待干预期间自然完成 → 清理本轮 `wake_packet.json` → 推进至 `task.accepted`」。
3. **R2 P1-3（发布失败保留 `wake_pending` 并可重试）**：`_check_budget` 单独捕获发布异常、记 `ops.jsonl`（`supervisor.budget.wake_publish_failed`）、不写 `WAKE_INVALID` 占坑、保留 `wake_pending`（`wake_requested_at=None`）并在下 tick 重试；`confirm_wake_published` 校验磁盘上已存在同 `(dispatch_id, wake_id)` 包才转 `awaiting_intervention`。
4. **R2 P1-4（共享锁与包身份严格校验）**：`write_wake` 锁内校验既有包仅允许等包重放或显式 `replace_wake=(dispatch_id, wake_id)` 替换；`_publish_wake_pinned` 同时核对 `dispatch_id` 与 `wake_id`；`supervisor_wake.wait()` 使用 `object_pairs_hook=_unique_keys` 拒重复键。
5. **R2 P1-5（本地绑定缺 `wait_reclaimed` 不假报 kill 成功）**：`_reclaim_bound_control` 在 `wait_reclaimed is None` 时返回 `False` 回落等待常驻端确认 `status=="killed"`。
6. **R2 P1-6（强制绑定派发/唤醒/幂等键 + `kill` 待确认期不可被 `extend` 撤销）**：`intervene` 强制非空安全 token（`dispatch_id`、`wake_id`、`idempotency_key`），`last_wake_id` 参与重放比对；`pending_action=="kill"` 期间拒绝非原重放命令（含 `extend`）。
7. **R2 P1-7（派工前预校验 + 原子合写 `start_run`）**：`_launch` 在 `start_dispatch` 写 `dispatch.started` 和起进程前调用 `prepare_run` 预校验 `task_budget_s`/`timeout_s`/`grace_s` 上限与溢出，启动后以单锁单写 `start_run` 原子落盘 `active` 与 `duty`。
8. **R2 P2-1（Windows 句柄绑定删除）**：`_unlink_if_matches` 用 `GENERIC_READ|DELETE` 句柄验内容并在同一句柄上 `SetFileInformationByHandle(21/4)` 删除（若已被并发 POSIX rename 替换则 `nNumberOfLinks==0` 安全退出不误删新包）；有并发替换回归断言。
9. **R2 P2-2（待清包身份持久化恢复）**：`RunBudgetState.pending_clear_wake_id` 在删包前落盘，删包后清空；重放/`complete_run`/`evaluate`/`WakeService.tick` 的 `flush_pending_clear` 均可续清（保留 T05 `clear_wake=False` 假死切组例外）。
10. **R2 P2-3（超大 `--wait-timeout-s` 受理前上限校验）**：`_intervene` 受理前用 `parse_positive_int_arg` 校验上限，400 位整数报 `E_FIELD_OUT_OF_RANGE` 不改盘。

## 输出格式

请按以下格式输出（简洁、给精确 `file:line`）：
- 结论：`PASS` / `FAIL`
- 计数：`P0=N, P1=N, P2=N, P3=N`
- 逐条 Findings（如有）：严重度、位置（`file:line`）、问题、修复建议。
