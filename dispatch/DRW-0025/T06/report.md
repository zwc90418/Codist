STATUS: done

# DRW-0025/T06 施工报告：`supervisor_budget`（软预算 `task_budget_s` 介入 + 值班熔断）

## 结论

- 已按 `drawings/DRW-0025.md`（rev1）T06 及督导裁定 R1（`dispatch/DRW-0025/T06/ruling-1.md`）、R2（`dispatch/DRW-0025/T06/ruling-2.md`）完成实现、测试与五轮独立只读自评审收口。
- **本次把常驻消费接线落进 `supervisor_wake`**（供督导在图纸 rev2 更正 T06 的 `not_consumed`）。
- 最终独立只读复审 `dispatch/DRW-0025/T06/codex-r5.md` 结论为 **`PASS`（`P0=0, P1=0, P2=1 (advisory), P3=0`）**；`t06-r6` 全部 9 项门禁（含 57 项定向测试与 `codist.arch check`）均 `exit=0`。

---

## 1. 交付文件与行数（全部 ≤400 行，无 `arch/**` 例外）

| 文件 | 层 | 行数 | 关键改动（`file:line`） |
|---|---:|---:|---|
| `src/codist/supervisor_budget.py` | `domain` | 396 | 新建：`SupervisorBudget`（`:254-396`）软水位判定与两阶段发包 `evaluate`（`:321-336`）、`kill`/`extend` 幂等介入 `intervene`（`:343-364`）、`confirm_killed`/`complete_run`（`:365-380`）、值班熔断 `start_run`/`record_dispatch`/`on_inflight_settled`/`resume_duty`（`:304-314, 381-396`）、钉目录原子 IO 与同句柄/同 inode 清包（`:26-127, 208-240`） |
| `src/codist/supervisor.py` | `cli` | 395 | 接入 `intervene` 子命令 `_intervene`（`:274-311`）、本地绑定 `_reclaim_bound_control`（`:37-44`）与独立进程 `_wait_kill_confirmed`（`:47-57`）；`run` 首 tick 先 `flush_pending_clear` + `runtime.facts()`（`:354-362`） |
| `src/codist/supervisor_wake.py` | `service` | 351 | 消费 `SupervisorBudget`：`_check_budget`（`:199-221`）读 `effective_budget_s` 并附实时 `status.json` + `stream.log` 尾部；`_poll` 本地停滞回收传 `clear_wake=True` 清理失效 `soft_budget` 包（`:240`）；`_launch` / `_breaker_pause` / `_finish_budget` 值班熔断门控（`:117-125, 180-195`）；`start_dispatch` 删假无限值，非 DSH 传 `exec_timeout = None`（`:342`）；保留红步骤核验同名别名（`:12`） |
| `src/codist/worker_receipt.py` | `domain` | 397 | 承接原 `supervisor_wake.py:47-93` 红步骤核验助手 `_out_actual_exit` / `_parse_red_records` / `_verify_red_evidence`（`:345-397`，纯 `read` 回调注入，不依赖 `service`/`io`/`cli`） |
| `src/codist/channel_adapter.py` | `io` | 283 | 新增受督导无截止模式（`ChannelAdapter.__init__` `:174-183` 识别显式 `control` 或 `control.runner`；`_execution_context` `:165-172` 无 `control` 时拒绝 `timeout=None` 报 `E_FIELD_OUT_OF_RANGE`，有 `control` 且 `timeout_s=None` 时透传 `None`；`_native_argv` `:77-79` 对 `agy` 省略 `--print-timeout`） |
| `src/codist/process_tree.py` | `io` | 246 | `_run_tree`（`:197-202`）无 `control` 拒绝 `timeout=None`（`E_FIELD_OUT_OF_RANGE`）；有 `control` 且 `timeout=None` 时 Windows `_wait`（`:59-75`）与 Linux `_LINUX_OWNER`/`_linux_process`（`:170-177, 234-236`）跳过独立 deadline，仅等进程退出或 `control.cancel()` 显式回收进程树 |
| `tests/test_supervisor_budget.py` | test | 1599 | 追加 `SoftBudget`、W-07 负例、`Breaker`、`DaemonClosedLoop`（含常驻 `extend`/`kill`/c3 三态与执行器受督导无截止正负例） |
| `tests/test_supervisor_wake.py` | test | 672 | 仅修改 R2 2a 授权的两处 `Stall` 断言（见 §4 diff 证据），其余全部断言逐字未动 |

---

## 2. 六步与补充门禁证据（全部工具追加至 `dispatch/DRW-0025/T06/run/gates.log`）

| 步 | 证据 | 退出 | SHA-256 |
|---|---|---:|---|
| C-01 | `run/01-C-01-red.out` | 1（预期） | `2f2183da803c4911cac1d410391cbc829e19f9d58a1635cfbd8d083002c04531` |
| C-02 | `run/43-C-02-r6.out` | 0 | `e27065a35f8c288889788a7a6fe6daffb9c717ecbc53f7206c7e598483d432a7` |
| C-03 | `run/44-C-03-r6.out` | 0 | `bea619f5b8b93413adb4626181ee4cd25ec123ae65b3997a49259082837204ac` |
| C-04 | `run/45-C-04-r6.out` | 0 | `f81b9793c5cab6514e6223945a86a2fd211ce5902dec4769dbe3aad5354a6cf9` |
| C-05 | `run/46-C-05-r6.out` | 0 | `f25e619ee5e11c89ebf05d8c892bf6e27f1518cc1937342e4238d581bf6f445a` |
| C-06 | `run/47-C-06-r6.out` | 0 | `9030bb688086b3f26406f7948ea514203e28e3d14bc6e9193a1db661eb5c2baf` |
| 常驻软预算闭环（5/5 ok） | `run/48-daemon-soft-budget-r6.out` | 0 | `38e8781f629d8b25fb7dab7dc507f561955bbc77ff2a278b37b9176ed42b477a` |
| 常驻值班熔断门控（1/1 ok） | `run/49-daemon-breaker-r6.out` | 0 | `051bb0d74a62b3505a71373e64f7c0399773269297df9b9f9c9a46fef5ab7bd2` |
| 定向 4 套件（57/57 ok） | `run/50-targeted-r6.out` | 0 | `f6772b9365c3cc66a9c75343368d22bdf46db182a76c41426f0a00d1bafc3742` |
| 架构检查（仅允许 `W_ARCH_PLANNED_MATERIALIZED`） | `run/51-arch-check-r6.out` | 0 | `775f90112fd16d6337a12459ffc9c4685f48b4d13b5cfed5930958556b8747b4` |

- 红步骤历史证据：`run/01-C-01-red.out`（`actual_exit: 1`，`AssertionError` 非 `ImportError`，mtime 早于全部实现文件）。

---

## 3. AC-202 c1–c4 逐条核验定位（文件 + 行号 + 输出 SHA-256）

### AC-202 c1：配置段读写校验、旧配置零改动兼容与 `worker_type` 轴解析

- 实现：`src/codist/supervisor_budget.py:287, 301-303`、`src/codist/supervisor_wake.py:189-195, 200-203`
- 测试断言：`tests/test_supervisor_budget.py:58-183`（全局/项目级配置合并、`management` 在 `milestones`/`drawing` 两 stage 均解析同一 `worker_type` 轴预算、缺省 `supervisor` 段旧 `config_digest` 逐字节不变）与 `:1172-1174`
- 证据：`run/45-C-04-r6.out`（`exit=0`，sha256 `f81b9793c5cab6514e6223945a86a2fd211ce5902dec4769dbe3aad5354a6cf9`）

### AC-202 c2：`task_budget_s` 达限存活 + `kill` 回收进程树 + `extend` 续跑不按旧水位暂停

- **关键判据「`task_budget_s` 达限时进程仍存活」断言位置**：
  - `tests/test_supervisor_budget.py:491-494`（Part A 达软水位 `control_a.cancelled` 为 False、`future_a.done()` 为 False、`pid_a == "alive"`）
  - `tests/test_supervisor_budget.py:557-560`（Part B 达软水位 `pid_b == "alive"`）
  - `tests/test_supervisor_budget.py:1184-1186`（常驻 `WakeService` 闭环达软水位真进程存活且附实时 `status.json` + `stream.log` 尾部）
  - `tests/test_supervisor_budget.py:1241`、`tests/test_supervisor_budget.py:1488`（自然完成与独立 CLI `kill` 闭环达限存活）
- **`extend` 后常驻循环不再按旧水位暂停且正常验收**：
  - 实现：`src/codist/supervisor_budget.py:360-364`、`src/codist/supervisor_wake.py:204-208`
  - 断言：`tests/test_supervisor_budget.py:562-616`（纯域 + 幂等重放 + 再次触达新水位）与 `:1164-1230`（真实常驻闭环：20s 达限 → CLI `extend --extra-seconds 40` → 35s 越过旧水位返回 `in_flight` 不暂停 → 45s 正常完结走完 `complete`/`reviewing`/`accept`）
- **`kill` 后真实进程树回收且 `status=="killed"`**：
  - 实现：`src/codist/supervisor.py:274-311`、`src/codist/supervisor_budget.py:356-371`、`src/codist/supervisor_wake.py:213-220, 243-253`
  - 断言：`tests/test_supervisor_budget.py:509-527`（本地绑定 `kill`）与 `:1477-1524`（独立子进程 CLI `python -m codist.supervisor intervene --action kill` 驱动常驻端回收真进程树，断言 `reclaimed_live == True`、`pid == "dead"`、`status == "killed"`、`dispatch.ended` 记 `reason == "killed"`）
- 证据：`run/43-C-02-r6.out`（sha256 `e27065a35f8c288889788a7a6fe6daffb9c717ecbc53f7206c7e598483d432a7`）、`run/48-daemon-soft-budget-r6.out`（sha256 `38e8781f629d8b25fb7dab7dc507f561955bbc77ff2a278b37b9176ed42b477a`）

### AC-202 c3：假时钟失联安全垫三态 + 执行器受督导无独立截止模式

- 实现：`src/codist/supervisor_budget.py:334-336`、`src/codist/supervisor_wake.py:213-218, 243-253, 342`、`src/codist/channel_adapter.py:77-79, 165-183, 211`、`src/codist/process_tree.py:59-75, 170-177, 197-202, 234-236`
- **三态逐条断言**：
  1. **只过宽限未到 `timeout_s` 不回收**：`tests/test_supervisor_budget.py:669-692`（纯域）与 `:1530-1541`（常驻真进程，进程保持 `alive`，`status == "awaiting_intervention"`）
  2. **只到 `timeout_s` 未过宽限不回收**：`tests/test_supervisor_budget.py:701-724`（纯域）、`:1552-1565`（真实墙钟 2.3s 越过 `timeout_s=1 + grace_s=1` 仍存活）与 `:1573-1586`（达软水位且墙钟与注入时钟均越过 `timeout_s=2`、宽限未满仍存活）
  3. **两者均满足且无人响应才回收进程树**：`tests/test_supervisor_budget.py:693-699`、`:726-732`、`:1543-1550`、`:1566-1571`、`:1588-1595`（返回 `reclaiming/reclaimed_unreachable`，真进程变为 `dead`，落盘 `status == "reclaimed_unreachable"`）
- **执行器无独立截止与两条正负例 + `agy` 省略 `--print-timeout`**：
  - `tests/test_supervisor_budget.py:1368-1379`：`start_dispatch` 对非 DSH 传 `timeout_s=None`，`dispatch.requested` 仍记录 `timeout_s=2`
  - `tests/test_supervisor_budget.py:1381-1475`（`test_executor_supervised_no_deadline_and_negative_cases`）：①无 `control` 传 `None` 被 `ChannelAdapter` 与 `process_tree.run_process` 均拒报 `E_FIELD_OUT_OF_RANGE`；②`agy` 通道在 `TreeControl` + `timeout_s=None` 时省略 `--print-timeout` 且不含 `Nones`；③有 `TreeControl` 传 `None` 执行器不按时长杀、仅在 `control.cancel()` 后回收真实进程树
- 证据：`run/47-C-06-r6.out`（sha256 `9030bb688086b3f26406f7948ea514203e28e3d14bc6e9193a1db661eb5c2baf`）、`run/48-daemon-soft-budget-r6.out`（sha256 `38e8781f629d8b25fb7dab7dc507f561955bbc77ff2a278b37b9176ed42b477a`）

### AC-202 c4：值班熔断 `on_breaker=pause|continue` 两态 + 常驻门控

- 实现：`src/codist/supervisor_budget.py:193-194, 244-253, 292-293, 304-314, 381-396`、`src/codist/supervisor_wake.py:117-125, 154-155, 180-195`
- **`pause` 态**：`tests/test_supervisor_budget.py:892-936`（纯域）与 `:1020-1057`（常驻门控：达 `max_duty_dispatches=1` 进 `draining_to_pause` 不杀在途轮、写 `breaker_brief.md`，收尾后转 `paused` 发 `duty_breaker` 暂停，人工 `resume_duty` 后继续派发 T02）
- **`continue` 态**：`tests/test_supervisor_budget.py:938-967`（纯域）与 `:1059-1091`（常驻门控：3 任务跨 `max_duty_dispatches=2`，第 2 任务写简报并重置 `dispatches=0`，第 3 任务自动续跑不重复熔断）
- **`null` 不限轮次**：`tests/test_supervisor_budget.py:969-981`
- 证据：`run/44-C-03-r6.out`（sha256 `bea619f5b8b93413adb4626181ee4cd25ec123ae65b3997a49259082837204ac`）、`run/49-daemon-breaker-r6.out`（sha256 `051bb0d74a62b3505a71373e64f7c0399773269297df9b9f9c9a46fef5ab7bd2`）

### W-07 负例（非法 `--action` / 非正 `--extra-seconds` / 身份与冲突拒绝）

- 断言：`tests/test_supervisor_budget.py:734-872`
- 证据：`run/46-C-05-r6.out`（sha256 `f25e619ee5e11c89ebf05d8c892bf6e27f1518cc1937342e4238d581bf6f445a`）

---

## 4. R2 拍板 2a：修改 `tests/test_supervisor_wake.py` 两处 `Stall` 断言的理由与精确 Diff 证据

- **修改理由（按督导裁定 R2 2a）**：`tests/test_supervisor_wake.py:615-619` 与 `:653-659` 两条断言是在 **T05 时还不存在 `soft_budget` 生产者**的前提下写的，断言「停滞回收后保留软预算包」。T06 引入生产者后，这个行为变成「用一个对本轮已失效的包把下一 tick 顶住」，而 `kill`/`extend` 对已完结轮次都是空操作——**是坏行为，不是契约**。现统一为 T06 语义：本地停滞回收前按本轮身份清理失效的 `soft_budget` 包（`src/codist/supervisor_wake.py:240` 传 `clear_wake=True`）。
- **只改这两处、其余全部断言逐字未动的 `git diff -U2 tests/test_supervisor_wake.py` 证据**：

```diff
diff --git a/tests/test_supervisor_wake.py b/tests/test_supervisor_wake.py
index 972d233..cbf88e4 100644
--- a/tests/test_supervisor_wake.py
+++ b/tests/test_supervisor_wake.py
@@ -615,7 +615,6 @@ class Stall(Fixture):
         self.assertEqual(self.tick()["action"], "channel_cooled")
         if soft_budget:
-            self.assertEqual(self.pull()["trigger"], "soft_budget")
+            self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())
             self.assertEqual(len(self.events("dispatch.requested")), 1)
-            (self.root / supervisor_wake.WAKE_PATH).unlink()
         self.assertEqual(self.tick()["action"], "dispatch")
         self.assertEqual(self.wake.active.run.group["model"], "second")
@@ -652,10 +651,9 @@ class Stall(Fixture):
         self.wake.active.future.result(timeout=5)
         self.assertEqual(self.tick()["action"], "channel_cooled")
-        self.assertEqual(self.tick()["action"], "paused")
-        self.assertIsNotNone(self.wake.loop._stop_cause)
+        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())
+        self.assertIsNone(self.wake.loop._stop_cause)
         stall_state = json.loads((self.root / supervisor_wake.STALL_PATH).read_bytes())
         self.assertEqual((stall_state["target"], stall_state["count"]), (TARGET, 1))
         self.wake.loop.lock.release()
-        (self.root / supervisor_wake.WAKE_PATH).unlink()
 
         self.service(start=start)
```

---

## 5. 独立只读自评审记录（共 5 轮，全部落盘且与原文件逐字一致）

| 轮次 | 评审文件 | 结论 | P0 | P1 | P2 | P3 | 备注 |
|---|---|---|---:|---:|---:|---:|---|
| R1 | `dispatch/DRW-0025/T06/codex-r1.md` | FAIL | 0 | 7 | 3 | 0 | 触发裁定 R1 扩写 `supervisor_wake.py` |
| R2 | `dispatch/DRW-0025/T06/codex-r2.md` | FAIL | 0 | 7 | 3 | 0 | 收口常驻闭环自然完成、发布重试、身份锁与本地绑定 |
| R3 | `dispatch/DRW-0025/T06/codex-r3.md` | FAIL | 0 | 5 | 2 | 0 | 收口带旧包重启 CLI 清包、本地 `wait_reclaimed` 与 DSH 替换 |
| R4 | `dispatch/DRW-0025/T06/codex-r4.md` | FAIL | 0 | 4 | 2 | 0 | 触发裁定 R2：P1 #2/#4 本轮修复，余 4 项转债 |
| R5 | `dispatch/DRW-0025/T06/codex-r5.md` | **PASS** | **0** | **0** | **1** | **0** | P0/P1 清零；1 条 advisory P2 note（`tests/test_supervisor_budget.py:1461` 测试失败路径 `try/finally` 取消） |

---

## 6. 已知残留（按裁定 R2 转债 + R5 advisory note）

| # | 来源 | 内容 | owner | due |
|---|---|---|---|---|
| 1 | `codex-r4.md` P1 #1 | 快速完成或启动对账先转终态时，按已提交 `dispatch.started` 幂等补账防漏计值班派发 | `supervisor` | `M9b` |
| 2 | `codex-r4.md` P1 #3 | 重启且磁盘已有旧 `soft_budget` 包时，先按账本核验 `wake_pending` / DSH 孤儿再决定确认、替换或停机 | `supervisor` | `M9b` |
| 3 | `codex-r4.md` P2 #1 | POSIX `_unlink_if_matches` 将外部替换新包移至 `.del` 后若在还原前崩溃，持久化可恢复暂存身份并在重启核对还原 | `supervisor` | `M9b` |
| 4 | `codex-r4.md` P2 #2 | `codist/supervisor-budget@1` 旧快照缺少 `last_dispatch_id` 时的向后兼容读取或升版迁移 | `supervisor` | `M9b` |
| 5 | `codex-r5.md` advisory P2 | `tests/test_supervisor_budget.py:1461` 测试失败路径建议在 `ThreadPoolExecutor` 内加 `try/finally: control.cancel()` 防超时挂起（测试加固 note，不影响 AC-202） | `supervisor` | `M9b` |

---

## 7. 合规声明

- 未修改任何禁止写路径（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`docs/PROGRESS.md`、`arch_ratchet.py`、`closure_model.py`、`portability.py`、`ledger_core.py`、`ledger_shapes.py`）。
- 未写 Git、未写仓库账本、未跑全量套件、未建 DSH 子会话、未写 `run/inbox/*.done.json`。
- `report.md` 在 `codex-r5.md` 落盘后一次性写入。
