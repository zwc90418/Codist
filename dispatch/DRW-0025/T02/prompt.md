<!-- preflight: task=DRW-0025/T02 drawing=DRW-0025 stage=build write=src/codist/supervisor.py,src/codist/supervisor_loop.py,tests/test_supervisor_loop.py -->

# T02：`supervisor_loop` 单实例守护锁 + 2s tick + 心跳节流 + `ops.jsonl` 轮转 + `logs` 子命令

你是本仓施工 worker。按 `drawings/DRW-0025.md`（rev1，`drawing_hash=bfc7db20…`）的 **T02** 施工，
只交付 T02 的 4 条证据 `C-01…C-04`。上游 pin：PRD **rev40**、ARCH **rev35**（`95848892…`）。
T01 已交付并 `task.completed`（账本 seq 429），`supervisor.py` 与 `supervisor_config.py` 已在盘上。

## 派工前置（不符就停手报 `BLOCK_`）

- `py -X utf8 -m codist.next --json` 的 `target` 应为 `DRW-0025/T02`（`task.activated` seq 430）。
- 先读 `src/codist/supervisor.py`（87 行）与 `tests/test_supervisor_budget.py` 现有写法，**沿用**同一套
  `_Parser(allow_abbrev=False)`、错误码与 `--json` 约定。

## 硬规矩（违反任何一条本轮作废）

1. **只申请不自裁**：图里说不清、或要改图里没列的既有文件 → 写 `blocked.md`（首行 `STATUS: blocked`，
   给 `PROPOSE: repair|fix-only|continue` + 理由），停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
   `docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、
   `src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py`。
   本轮写集只有三个文件：`src/codist/supervisor_loop.py`（新建）、`src/codist/supervisor.py`（改，**保持 ≤400 行**）、
   `tests/test_supervisor_loop.py`（新建）。
3. **不写 Git**、不写账本事件、不跑 `codist.drawing check --stage full`、不跑全量套件。
4. **先红后绿**：`C-01` 必须是**真失败**——测试文件已存在、调真实入口 `python -m codist.supervisor run`，
   因排他锁/循环未实现而 `AssertionError`（**不许** `ImportError`/`ModuleNotFoundError`）。
5. **报告只能在评审产物落盘后写**：`codex-r1.md`（及修完后的 `codex-r2.md`）落盘并被 `report.md` 逐份引用前，
   不要创建 `report.md`；卡住只能写 `blocked.md`。
6. 新增错误码**不授权**：本轮只准用已有的 `E_SUPERVISOR_ALREADY_RUNNING`；若你认为需要新码 → `blocked.md`。

## 交付（对应图里 T02 的 steps）

1. **单实例守护锁**：`run/supervisor/supervisor.lock`，操作系统级排他（Windows 用 `msvcrt.locking` 或
   `os.O_CREAT|O_EXCL` + 文件句柄持有，Linux 用 `fcntl.flock`；**不得**只靠 PID 文件判活），
   进程退出/信号后自动释放；并发第二个实例**立即**退非零并报 `E_SUPERVISOR_ALREADY_RUNNING`，
   **不破坏**在途状态（锁文件、心跳、`ops.jsonl` 一律不被第二个实例改写）。
2. **2s tick 主循环 + 优雅停机**：`supervisor run` 启动循环；`SIGINT`/`SIGTERM` 后当前 tick 收尾再退出（退 0）；
   循环必须可注入停止条件（测试用 `--max-ticks N` 或注入 stop 回调），**测试里不许有真实 2s 睡眠**。
3. **心跳节流**：≥5s 才写一次 `run/supervisor/heartbeat.json`（同目录临时文件 + `os.replace` 原子替换）；
   时间取注入时钟；空转 tick **零账本写入**（用 `Ledger` 的 append 计数证明）。
4. **`ops.jsonl` 轮转**：`run/supervisor/ops.jsonl` 超过 2MB 自动轮转（保留一份 `.1`），轮转后新文件继续写；
   日志条目按稳定键序序列化（`sort_keys`）。
5. **`codist.supervisor logs`**：`--tail N`（正整数）、`--since <ISO-8601 带时区>`、`--level <枚举>`；
   非法参数（未知 `--level`、非正 `--tail`）当场 `E_FIELD_OUT_OF_RANGE` 退 2，且**不破坏** `ops.jsonl`。
   读取走流式 tail，不要整文件读进内存再过滤大文件。

## 证据（`steps[].run.cmd` 逐字复跑，落 `dispatch/DRW-0025/T02/run/`）

- `C-01`：`tests.test_supervisor_loop.SingleInstance.test_second_instance_rejected`
- `C-02`：同上（实现后转绿；证明锁 + 优雅停机）
- `C-03`：`tests.test_supervisor_loop.Telemetry.test_idle_zero_ledger_heartbeat_throttle_rotation_and_logs_filter`
- `C-04`：`tests.test_supervisor_loop.LoopAndLogs.test_invalid_logs_filter_rejected`

另加定向回归（落 `run/05-targeted.out`）：
`py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget tests.test_agents_config`

## 自评审（只读，不许跑套件）

```
codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0025/T02/codex-r1.md -
```
提示从 stdin 传入；要求按 P0/P1/P2 分级给 `verdict`，并另写机器可读 `codex-r1.json`
（形状照 `dispatch/DRW-0025/T01/codex-r8.json`）。P0/P1 修完再 `codex-r2`，最后才写 `report.md`
（`STATUS: done`，逐份引用收据与 sha256）。

## 已知背景（不是你本轮的责任，写进 `report.md` 的「已知残留」）

- `dispatch.requested/started/ended` 目前没有任何 CLI 会写（图里 T02 不含派发事件，别去补）。
- `DRW-0025` 的 T06 步骤引用了 `tests/test_supervisor_budget.py` 的未来方法，`drawing check --stage list`
  有 9 条 `E_CREATED_COVERAGE`，处置是出图纸 rev2，督导侧安排。
