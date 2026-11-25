STATUS: blocked
PROPOSE: fix-only

# DRW-0025/T06 阻塞申请（R2）：按 R1 裁定上报 c3 执行器无截止授权、T05 测试合同冲突与 400 行红线

## 阻塞结论

- 按 R1 裁定（`dispatch/DRW-0025/T06/ruling-1.md`）已完成 `supervisor_wake.py` 常驻消费接线（`effective_budget_s` 软水位、实时 `status.json`/`stream.log` 尾部证据、c3 调用侧大超时、值班熔断门控与在途收尾）并历经三轮独立只读自评审与回归加固（`codex-r2.md` → `codex-r3.md` → `codex-r4.md`），当前白名单 4 文件全部过测（`t06-r5` 48 项定向测试全绿、`arch check` exit=0；行数：`supervisor_budget.py` 396 行、`supervisor_wake.py` 398 行、`supervisor.py` 395 行；`channel_adapter.py` 未改动）。
- 最新只读复审 `dispatch/DRW-0025/T06/codex-r4.md` 结论为 **`FAIL`（`P0=0, P1=4, P2=2, P3=0`）**，暴露出 **3 类在当前写集白名单与 400 行硬红线下无法自解的阻断点**，均属于 R1 裁定明确要求「做不到就再 blocked、写清具体行号与迁移建议」的情形。按硬规矩 1 停手上报，**未创建 `report.md`**。

## 阻断点 1：不改 `channel_adapter.py` 与 `process_tree.py` 无法满足 AC-202 c3（对应 `codex-r4.md` P1 #2）

- **为何调用侧无法绕开**：
  1. `supervisor_wake.py:393` 已按调用侧最大可能方案向非 DSH 执行器传入 `exec_timeout = 2 * MAX_BUDGET_SECONDS + 86400`（63,158,400s，严格大于任意合法配置 `max(effective_budget_s, timeout_s) + grace_s`）。
  2. 但 `supervisor_budget.py:334` 按 **实际发包确认时刻 `wake_requested_at`** 起算失联宽限 `grace_s`（而非理论软水位时刻），且 `src/codist/supervisor_config.py:99` 允许任意正整数 `tick_s`（停机重启/发包重试也会顺延 `wake_requested_at`）。因此只要执行器层存在任意有限整数超时，物理截止仍可能先于 `wake_requested_at + grace_s` 杀死进程树。`codex-r4.md` 明确判定：**「现有调用接口不能靠换一个有限整数保证 c3。应按 R1 申请授权，为受督导的非 DSH 执行增加无独立截止模式，贯通 `channel_adapter.py:166` 与 `process_tree`，保留显式取消。」**
- **必须修改的精确位置**（两文件均有充足行余量，无需塞入督导语义，仅支持调用侧传入「无独立截止、由 `TreeControl.cancel()` 显式回收」）：
  - `src/codist/channel_adapter.py`（当前 **275** 行，预计 +15 行）：
    - `:164-170`（`_execution_context`）：当前把 `group["timeout_s"] is None` 回落为 `legacy_timeout_s = MAX_WALL_S`（1800s），且拒绝非正整数；需增加显式无独立截止通道参数（仅当调用方传入 `TreeControl` / 受督导模式时允许 `timeout=None`，默认非受督导路径仍严格要求正整数 `timeout_s`）。
    - `:77-78`（`_native_argv`）：`agy` 通道在 `timeout is None` 时省略 `--print-timeout`（避免拼出 `Nones`）。
    - `:203, 226, 232`：透传 `timeout: int | None` 至 `_default_runner` / `control.runner`。
  - `src/codist/process_tree.py`（当前 **238** 行，预计 +12 行）：
    - `:59-71`（Windows `_wait`）：`:63` 的 `deadline = time.monotonic() + timeout` 在 `timeout is None` 时报 `TypeError`；当 `control is not None and timeout is None` 时跳过 deadline，仅等待 `process.poll()` 与 `control.cancelled`。
    - `:169-175`（Linux `_LINUX_OWNER`）与 `:227`（`_linux_process`）：`:169` 的 `int(sys.argv[2])` 要求整数；当 `control is not None and timeout is None` 时传哨兵 `0`（仅监听 `cancel_fd` 与子进程退出，不设独立 deadline）。

## 阻断点 2：`codex-r4.md` P1 #4 与 T05 既有测试合同直接冲突（白名单外测试文件）

- **`codex-r4.md` P1 #4** 要求：本地停滞（`active.stalled`）回收时，不得用 `clear_wake=False` 把已失效的 `soft_budget` 唤醒包留在磁盘上（否则下一 tick 会被旧包暂停且 `kill/extend` 对已完结轮次均无效），应在完成前按本轮身份清包。
- **白名单外既有测试冲突**：`tests/test_supervisor_wake.py`（不在 T06 写白名单内）两条 T05 测试明确反向断言 `soft_budget` 包在本地停滞回收后**必须留在磁盘并暂停下一 tick**：
  - `tests/test_supervisor_wake.py:615-619`（`Stall.assert_stall_switch(soft_budget=True)`）：`channel_cooled` 后断言 `self.pull()["trigger"] == "soft_budget"`，随后手动 `unlink`。
  - `tests/test_supervisor_wake.py:653-659`（`Stall.test_consecutive_stalls_persist_across_pause_and_restart`）：`channel_cooled` 后断言下一 tick 返回 `{"action": "paused"}` 且 `_stop_cause` 非空。
- 两边要求互斥：不动 `tests/test_supervisor_wake.py` 就无法按 `codex-r4.md` P1 #4 清包。

## 阻断点 3：修复余下 4 项发现触及 400 行硬红线

当前行数已贴近 400 行上限，且源码已高度紧凑：

| 文件 | 当前行数 | 余量 | 余下发现所需净增行数 | 可迁移段落与落点建议 |
|---|---:|---:|---:|---|
| `src/codist/supervisor_wake.py` | **398** | 2 | **~30–35 行**（R4 P1 #1 快速完成/重启对账 `dispatch.started` 幂等补账 ~14 行 + R4 P1 #3 重启带旧包时先核验 `wake_pending`/DSH 孤儿再决定是否停机 ~18 行） | 将 `:47-93`（**47 行**，纯红步骤证据核验 `_out_actual_exit`/`_parse_red_records`/`_verify_red_evidence`）迁入 `src/codist/worker_receipt.py`（当前 **340** 行 → 387 行，且已被 `supervisor_wake.py` 导入），可净释放 ~45 行。 |
| `src/codist/supervisor_budget.py` | **396** | 4 | **~20 行**（R4 P2 #1 POSIX 持久化可恢复 `.del` 清包与重启还原 ~15 行 + R4 P2 #2 `@1` 快照兼容缺省 `last_dispatch_id` ~5 行） | 将 `:30-127`（**98 行**，纯 Win32/POSIX 钉目录原子文件 IO `_pin_dir`/`_open_fd`/`_replace_pinned`/`_unlink_pinned`/`_unlink_if_matches`）迁出到独立基础 IO 助手模块（或由督导决定拆模块/登记 `arch/**` 计划模块），可使 `supervisor_budget.py` 降至 ~320 行并使 domain 层与底层 `ctypes`/`dir_fd` 解耦。 |
| `src/codist/supervisor.py` | **395** | 5 | 0 行（R3 P1-1 与 P1-3 已在 `codex-r4.md` 核实清零） | 无需变动 |

## 请督导裁定 R2（逐项确认）

1. **授权执行器无独立截止模式**：放行 `src/codist/channel_adapter.py` 与 `src/codist/process_tree.py`（仅增加 `control` 受督导下的 `timeout=None` 通道，不向执行器塞督导语义）。
2. **拍板本地停滞回收与 T05 `Stall` 测试合同（二选一）**：
   - **2a（推荐）**：授权修改 `tests/test_supervisor_wake.py:615-619, 653-659`，统一采用 T06 语义（本地停滞回收前按本轮身份清理失效 `soft_budget` 包，不再留无效 `kill/extend` 包阻塞下一 tick）；
   - **2b**：明确裁定保留 T05 行为（停滞回收保留旧 `soft_budget` 包等人工清理），豁免 `codex-r4.md` P1 #4。
3. **授权 400 行腾挪落点**：
   - 放行 `src/codist/worker_receipt.py` 承接 `supervisor_wake.py:47-93`（47 行红步骤核验助手）；
   - 明确 `supervisor_budget.py:30-127`（98 行钉目录原子 IO）的去向：由督导在 `arch/ARCH-0001.md` 登记新基础 IO 助手模块并授权新建，或给出替代落点。

## 历史复审计数（原样记录）与 `t06-r5` 证据摘要

- 复审轨迹：`codex-r1.md`（`FAIL`，`P0=0, P1=7, P2=3, P3=0`）→ `codex-r2.md`（`FAIL`，`P0=0, P1=7, P2=3, P3=0`）→ `codex-r3.md`（`FAIL`，`P0=0, P1=5, P2=2, P3=0`）→ `codex-r4.md`（`FAIL`，`P0=0, P1=4, P2=2, P3=0`）。
- R3 P1-1（真实 CLI 重启清待清包）与 R3 P1-3（本地绑定 `wait_reclaimed` 否定/超时回落）已在 `codex-r4.md` 核实清零。
- 最新证据（全部工具追加至 `dispatch/DRW-0025/T06/run/gates.log` 第 34–42 行，全部 `exit=0`）：
  - 红步骤历史证据：`run/01-C-01-red.out`（`exit=1`，sha256 `2f2183da803c4911cac1d410391cbc829e19f9d58a1635cfbd8d083002c04531`）
  - 6 步绿证据：`run/34-C-02-r5.out`..`run/38-C-06-r5.out`（全绿）
  - 常驻软预算闭环：`run/39-daemon-soft-budget-r5.out`（4/4 ok，sha256 `978c0d6fbfd37a954e4f01ea82ec05b5a8a78a872b55ae751fe8fddc222f6e2e`）
  - 常驻值班熔断门控：`run/40-daemon-breaker-r5.out`（1/1 ok，sha256 `1aaea91e54ba5a5454a421a183924d1e1bc8e6e6ece49b55b41e4dfe304f51f0`）
  - 定向 48 项：`run/41-targeted-r5.out`（48/48 ok，sha256 `270038259c6c67964a094c463731406a811e3a4fff6a4fb17eb6b4dc30584d9b`）
  - 架构检查：`run/42-arch-check-r5.out`（exit=0，sha256 `775f90112fd16d6337a12459ffc9c4685f48b4d13b5cfed5930958556b8747b4`）

## 合规声明

- 仅修改 R1 授权白名单 4 个源码/测试文件（`supervisor_budget.py`、`supervisor_wake.py`、`supervisor.py`、`test_supervisor_budget.py`）与 `dispatch/DRW-0025/T06/**`；未改 `channel_adapter.py`、`process_tree.py`、`tests/test_supervisor_wake.py`、`arch/**` 或任何禁止写路径；未突破 400 行红线；未写 Git、未写仓库账本、未建 DSH 子会话、未写 `run/inbox/*.done.json`、未创建 `report.md`。
