# DRW-0025/T06 只读代码评审（R1）

你是独立只读评审者（`-s read-only`），严禁修改文件、严禁跑测试套件或全量命令，只读源码、图纸、PRD、测试与证据文件。

## 评审范围与对照权威

1. 施工合同：`drawings/DRW-0025.md` 的 **T06**（6 步、W-07、EP-07、`done_when`、`must_not`、`declarations`）与 `prd/PRD-0001.md` 的 `REQ-176` / `AC-202`（c1/c2/c3/c4）。
2. 本次改动文件（仅限白名单 3 个文件）：
   - `src/codist/supervisor_budget.py`（新增，domain 层，≤400 行）
   - `src/codist/supervisor.py`（修改，cli 层，≤400 行，接入 `intervene` 子命令）
   - `tests/test_supervisor_budget.py`（修改，追加 `SoftBudget` 与 `Breaker` 离线用例并回归 `Config`）
3. 证据文件：`dispatch/DRW-0025/T06/run/01-C-01-red.out`..`08-arch-check.out` 与 `dispatch/DRW-0025/T06/run/gates.log`。

## 重点核查项

1. **红步骤先红后绿**：`01-C-01-red.out` 是否真实 `AssertionError`（非 `ImportError`）、`actual_exit: 1`、且 mtime 早于实现文件？
2. **软预算核心不变量（AC-202/c2）**：
   - 是否复用 `worker_budget.budget_exceeded` + 注入时钟？
   - 达 `task_budget_s` 时是否**严禁直接 kill**，保持真实进程存活并原子落盘含实时 `status.json` 与 `stream.log` 尾部的 `wake_packet.json`？
   - `supervisor intervene --action kill` 是否即刻回收进程树？`--action extend --extra-seconds N` 是否校验正整数（非法值返回 `E_FIELD_OUT_OF_RANGE`）、延长后按新水位重算并让进程无中断跑完？
   - `supervisor intervene` 走独立子进程或内存绑定时是否有并发、状态漂移或误删无关 `wake_packet.json` 风险？
3. **失联安全垫三态（AC-202/c3）**：
   - 只过宽限未到 `timeout_s`、只到 `timeout_s` 未过宽限 → 是否均不回收？
   - 两者都满足且无人响应 → 才允许按失联兜底回收进程树？
4. **值班熔断（AC-202/c4）**：
   - `on_breaker=pause` 是否不在途强杀、在途收尾后写简报优雅暂停？
   - `on_breaker=continue` 是否写报留痕后重置计数为 0、避免每 tick 重复熔断？
   - `max_duty_dispatches=null` 是否永不触发熔断？
5. **架构与安全纪律（R1–R22）**：
   - `supervisor_budget.py`（domain 层）是否零导入 `service`/`io`/`cli`/`subprocess`、零系统墙钟调用？
   - `supervisor_budget.py` 与 `supervisor.py` 是否均 ≤400 行、单方法 ≤150 行、类成员 ≤24？
   - 原子写盘、文件锁、符号链接/越界防护、重复 JSON 键、超大整数字符串、`bool` 伪装 `int` 是否均 fail-closed？
   - 是否零新增错误码（只用已有 `E_FIELD_OUT_OF_RANGE` / `E_SUPERVISOR_BUDGET_ACTION`）？
   - 既有 `SupervisorCli.test_unknown_subcommand_rejected` 等回归用例是否完整保留未弱化？

## 输出格式

请按以下格式输出（简洁、给精确 `file:line`）：
- 结论：`PASS` / `FAIL`
- 计数：`P0=N, P1=N, P2=N, P3=N`
- 逐条 Findings（如有）：严重度、位置（`file:line`）、问题、修复建议。
