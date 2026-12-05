# 独立代码评审题目：DRW-0025 / T02（r1）

你是本仓独立只读代码评审者。**严禁修改任何文件，严禁运行测试套件（会挂死/抢锁）**；仅通过只读检查源码、测试、图纸、裁定与收据文件给出严格、可复核的 `P0 / P1 / P2 / P3` 分级结论。

## 评审范围与上游契约

- 图纸：`drawings/DRW-0025.md`（rev1，`drawing_hash=bfc7db20…`）的 **T02**（`C-01…C-04`，`X-01…X-03`，`W-03`）
- 任务合同：`dispatch/DRW-0025/T02/prompt.md`
- 督导裁定 R1：`dispatch/DRW-0025/T02/ruling-1.md`
- 需求与验收：`prd/PRD-0001.md` rev40 的 `REQ-172` 与 `AC-198`（c1/c5 归 T02；c2/c3/c4/c6 归下游 T03）

## 本轮授权写集（共 7 个仓库文件，请逐一核对）

1. `src/codist/supervisor_loop.py`（新建，394 行，要求 ≤400 行，`service` 层）
2. `src/codist/supervisor.py`（修改，171 行，要求 ≤400 行，`cli` 层）
3. `tests/test_supervisor_loop.py`（新建，387 行）
4. `tests/test_supervisor_budget.py`（仅收缩 L255：`("run", "logs", "queue", "wait", "intervene")` → `("queue", "wait", "intervene")`）
5. `docs/capability-baseline.json`（按 AST 枚举追加 7 条 `cli:codist.supervisor*` 能力，全部 `claimed_by: "REQ-172"`，`ratchet.total`: 463 → 470；既有条目零改动）
6. `tests/test_code_capability_trace.py`（仅更新 `FROZEN_BASELINE_DIGEST` 常量与注释，未放松断言）
7. `tests/test_capability_claim_binding.py`（仅更新 463 → 470 常量与注释，未放松断言）

> 注意：工作树中另有**非本轮**的既有未提交改动（`ledger/current.jsonl`、`src/codist/review.py`、`src/codist/review_channel.py`、`tests/test_review_run_path.py`，来自 `dispatch/M9/REVIEW-PATH/report.md`），本轮 T02 未触碰；该既有改动导致 `tests/test_agents_config.py:172`（`channel.call_count` 期望 2 实际 1）在 `run/05e-targeted.out` 报 1 处失败（详见 `dispatch/M9/REVIEW-PATH/report.md` 说明 2）。请你在评审中一并核查该失败是否确实与 T02 无关。

## 核对清单

1. **单实例排他锁**：`run/supervisor/supervisor.lock` 是否为真正 OS 级排他锁（Windows `msvcrt.locking` / POSIX `fcntl.flock`），不靠 PID 判活、进程正常退出与强杀后内核自动释放、重复启动立即退非零报 `E_SUPERVISOR_ALREADY_RUNNING` 且不改写 `supervisor.lock`/`heartbeat.json`/`ops.jsonl`、且防御符号链接。
2. **2s tick 主循环与优雅停机**：`SIGINT`/`SIGTERM`（及 Windows `SIGBREAK`）后是否完成当前 tick 再退出 0，是否避免了 Windows 下长阻塞 `Event.wait` 吞信号，是否可注入时钟/睡眠/停止回调，测试里是否无真实 2s 睡眠。
3. **心跳节流与空转零账本**：`run/supervisor/heartbeat.json` 是否 ≥`heartbeat_s`（默认 5s）才写、是否同目录临时文件 + `fsync` + `os.replace` 原子写、是否走注入时钟、空转 tick 是否严格零账本写入（`Ledger.append` 未调用且 `ledger/` 字节不变）。
4. **`ops.jsonl` 轮转与 `supervisor logs`**：超限（默认 2 MiB，测试可注入小上限）是否自动轮转保留 `.1` 并在新文件继续写、条目键序是否稳定（`canonical_bytes` / `sort_keys`）；`logs` 是否支持 `--tail`/`--since`/`--level` 且走逆序分块流式 tail（不整文件读大文件）；非法参数（未知 `--level`、非正 `--tail`、无时区 `--since`、缩写选项 `--he`、非法 `--max-ticks`）是否当场退 2 报 `E_FIELD_OUT_OF_RANGE` 且不改写 `ops.jsonl`。
5. **CLI 与基线治理**：顶层与子命令 parser 是否均带 `allow_abbrev=False`、`doctor._capture_parser` 兼容、`test_supervisor_budget.py` 仅改 L255；能力基线是否精确等于 AST 枚举、新增项 `claimed_by` 全为 `REQ-172`、既有项与冻结集合一字未动；无新增错误码；无越权修改禁区文件。
6. **架构与规模红线**：`supervisor_loop.py`（`service` 层）未反向导入 `cli`/`adapter`/`agent`；`supervisor_loop.py` 与 `supervisor.py` 均 ≤400 行、单方法 ≤150 行、类成员 ≤24。
7. **收据核验**：核对 `dispatch/DRW-0025/T02/run/gates.log` 与同目录各 `.out` 文件的 SHA-256、退出码、C-01 真红（非 `ImportError`）与 C-02/C-03/C-04/05d-targeted-t02/06-arch-check 输出。

## 输出格式要求

1. 明确给出 `verdict`（`pass` 或 `fail`）以及 `P0 / P1 / P2 / P3` 计数。
2. 如有问题，逐条写明 `[P0|P1|P2|P3]`、`file:line`、问题事实与修复建议。
3. 文末附一个单独的 `json` 代码块，形状严格对齐 `dispatch/DRW-0025/T01/codex-r8.json`：
   ```json
   {
     "verdict": "pass",
     "findings": [],
     "summary": "..."
   }
   ```
