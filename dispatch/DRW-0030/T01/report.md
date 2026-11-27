STATUS: blocked

# DRW-0030/T01 施工报告（第 2 轮）：`argue_pending`（Dispatch `D-59a3c8c5b3614827821112e6b64f2102` / Run `9b90f6a4ec7b47ad883e5f0e8bf46107`）

## 1. 结论摘要

- **收尾状态**：**`argue_pending`**（已落盘 `run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/terminal.json`，`terminal_state = "argue_pending"`）。
- **验证全绿**：在 `DRW-0039` 收紧守卫（`src/codist/supervisor.py` 已无条件 fail-closed，移除 `allow_unleased`）后，本轮零改动源码与测试，重跑全部 3 条注册门（`C-01` 沿用上一轮未动红证、`C-02` 与 `C-03` 均退出 `0`）、`codist.arch check`（退出 `0`，`findings=[]`）以及全部 12 个相邻回归模块（**155/155** 用例在 `CODIST_LIVE_PROBE=1` 下全部退出 `0`）。
- **模块行数与仓外租约不变式**：
  - `src/codist/supervisor_lease.py`：**`397` 行**（上限 `<= 400`，本轮零改动）；
  - `src/codist/supervisor.py`：**`384` 行**（上限 `<= 400`，本轮零改动，严格保留已验收关闭的 `DRW-0039` 产物）；
  - `tests/test_supervisor_handover.py`：**`488` 行**（本轮零改动）；
  - 仓库工作树内 `lease.json` 扫描结果：`[]`；`~/.codist` 目录项：`['agents.json']`。
- **同派发 baseline 评审结果与争议说明**：
  - 主通道一次成功：`reviews/D-59a3c8c5b3614827821112e6b64f2102.json`（`mode = baseline`，`round = 1`，通道 `priority=1 codex/custom/gpt-6.2-astra`，`effort=high`，`codist.review check --blast` 退出 `0` `records="ok"`）。
  - 计数：**P0 = `0`，P1 = `1`（仅 `F-01`），开放 P2 = `0`，P3 = `0`**；结论 `fail`。
  - **唯一 P1（`F-01`，`BIZ_WIRING_MISSING`，`src/codist/supervisor.py:343`）存在明确范围/事实争议**：
    - 评审称 `SupervisorCli._run`（`src/codist/supervisor.py:343`）的 `if (caller := supervisor_lease.caller_from_env()) is not None: SupervisorLeaseGuard(root).authorize("run", caller)` 在未设置 `CODIST_SUPERVISOR_*` 环境变量时跳过 `authorize`，与 `queue add/drop`、`intervene` 不一致。
    - **争议理由（四条硬事实）**：
      1. **非本轮改动且禁改**：`src/codist/supervisor.py:343` 属于已验收关闭的 `DRW-0039` 产物（提交 `f2faa156`，本轮工作树与 `HEAD` 零差异）；`task_guidance.md` §2 明令「不许再改 `src/codist/supervisor.py` 的守卫（那是已验收关闭的独立图产物）；确有必要改，先报告再动」。
      2. **不在 `REQ-180` / `AC-206/c1` 范围内**：`AC-206/c1` 明确约束「Worker/Reviewer 或持旧 epoch 会话调**换图、交接、裁决命令** 100% 被拒并留 `capability.denied`」；`supervisor run` 是常驻督导守护进程启动入口，而非换图/交接/裁决管理命令（且当调用方带任何 `CODIST_SUPERVISOR_*` 身份时，第 343 行仍会严格鉴权并拒收 Worker/Reviewer/旧 epoch）。
      3. **强改会直接打断线上常驻启动器与既有回归**：常驻督导启动脚本 `scripts/supervisor_watch.py:85` 以无 `CODIST_SUPERVISOR_*` 环境变量方式拉起 `python -m codist.supervisor run --json`；同时 `tests/test_supervisor_wake.py` 存在 7 处无租约环境变量的 `supervisor.main(["run", ...])` 调用（第 172、187、273、287、482、491、500 行，均在 T01 写集外）。若改为无条件 fail-closed，常驻督导与 `test_supervisor_wake` 将立即全红。
      4. **`DRW-0039` 审验收口已认可当前边界**：`DRW-0039`（`reviews/D-b76e888df31a48ec89563489067d16a1.json`，`P0=0/P1=0/P2=0`）专门将 `queue add/drop`、`intervene` 与 `authorize_cli` 收紧为无条件 fail-closed，保留 `_run` 第 343 行不动，并已验收关闭。
    - 依硬规矩（不擅改已验收守卫、不自裁放行、不改写集外文件），本轮落 `argue_pending` 交督导裁决。

---

## 2. 注册门与实测证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |

### 2.2 全部三条注册门汇总（`run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |
| C-02 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 0 | run/02-C-02.out | e305f9cc3d44a5108a07f3b4f7d7e2495b623825846022d50f29b9b636a78acd |
| C-03 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_same_session_second_project_rejected | 0 | run/03-C-03.out | 3c0907c0a24c928bffaa73e5b49d526ff81093e572dd86488466db2d02b3652e |

> 说明：
> - `dispatch/DRW-0030/T01/run/01-C-01.out` 严格沿用上一轮改前红证（`722` 字节，mtime `1795812041.3394766`，字节与修改时间均零变动），并原样镜像至 `run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/01-C-01.out`。
> - `C-02`（`1.27s`）与 `C-03`（`0.92s`）同步写入 `run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/02-C-02.out`、`03-C-03.out` 与 `dispatch/DRW-0030/T01/run/02-C-02.out`、`03-C-03.out`。

### 2.3 架构检查与相邻模块回归

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**（`2.00s`），`findings=[]`（仅含既有的施工期 `W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED` 告警）；证据 `run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/04-arch-check.out`（SHA-256 `79324ffb9c7e7bd6610b67774e380893408d74f7ad1525be602470975113ddbf`）。
- `tests.test_supervisor_handover` 全量（3/3 OK）：退出码 **`0`**（`2.27s`）；证据 `run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/05-handover-full.out`（SHA-256 `7fbd789b44f9732c21f9a93ec26a761a877d71c1d7fd316c6c64c33a8cea2703`）。
- 相邻 12 模块全量回归（继承 `CODIST_LIVE_PROBE=1` 环境实跑，**155/155 OK**）：退出码 **`0`**（`137.23s`）；证据 `run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/06-adjacent-regression.out`（SHA-256 `e039df0ef755126e8b04b0ff7659adcd36f46edeecd098d4d816399ebde05ad9`）：
  - `tests.test_supervisor_handover`、`tests.test_supervisor_lease_guard`、`tests.test_supervisor_queue`、`tests.test_supervisor_budget`、`tests.test_supervisor_loop`、`tests.test_supervisor_wake`、`tests.test_supervisor_preview`、`tests.test_supervisor_briefs`、`tests.test_ledger_capability_denied`、`tests.test_ledger_handover_event`、`tests.test_capability_claim_binding`、`tests.test_code_capability_trace`。

### 2.4 模块实测行数

| 模块 | 实测行数 | 上限 | 状态 |
|---|---|---|---|
| `src/codist/supervisor_lease.py` | `397` | `<= 400` | 合规（本轮零改动） |
| `src/codist/supervisor.py` | `384` | `<= 400` | 合规（本轮零改动） |

---

## 3. 本轮受审束与 baseline 评审详情

- **受审束（已通过 `code_bundle.verify_bundle`）**：
  - `dispatch/DRW-0030/T01/task.diff`：`85,325` 字节，SHA-256 `54d5fee8d26304706170bd447144e2373f95a3084685451a7c839120dcdf5e03`（覆盖 `src/codist/supervisor.py` 相对开工前基线 `ba822814` 的完整改动，以及新建的 `src/codist/supervisor_lease.py` 与 `tests/test_supervisor_handover.py`）
  - `dispatch/DRW-0030/T01/code-bundle.json`：`3,691` 字节，SHA-256 `b3a821525d7d7f482a37df16f5de657a102bf79c5b9d294564a3bfa5a86b26d9`（`at = 2026-11-28T06:50:22+08:00`，`changed = ["src/codist/supervisor.py", "src/codist/supervisor_lease.py", "tests/test_supervisor_handover.py"]`，`undeclared = []`）
- **评审运行与产出**：
  - 命令：`python -X utf8 -m codist.review run --root . --type code --task DRW-0030/T01 --dispatch-id D-59a3c8c5b3614827821112e6b64f2102 --self-review-round 1 --at 2026-11-28T06:50:22+08:00 --report reviews/D-59a3c8c5b3614827821112e6b64f2102.json --json`
  - 运行日志：`run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/07-review-run-1.out`（退出码 `0`，耗时 `258.95s`，SHA-256 `c0d6c084957f46e50926faf1cc161439c43dafe2b23a5f613ea96a522ef9aff1`）
  - 评审记录：`reviews/D-59a3c8c5b3614827821112e6b64f2102.json`（`6,733` 字节，SHA-256 `3af9dc021010feccc1370395ec2e3656794d63710594f7cd354099f855331f68`）
  - 透镜原答：`dispatch/DRW-0030/T01/review-runs/D-59a3c8c5b3614827821112e6b64f2102/1/lens-answer.json`（`3,014` 字节，SHA-256 `f0719ec21c6ecfb9ed3966275462c884b0e1e72da0d14b93cc8c0b4dafa38096`）
  - 通道：`priority=1 codex/custom/gpt-6.2-astra`（`effort=high`，探针 `ok=true` `latency_ms=10703`，主通道一次成功、无失败回退）
  - `mode`：`baseline`（`round = 1`）
  - 计数：**P0 = `0`，P1 = `1`，开放 P2 = `0`，P3 = `0`**
  - 结论：**`fail`**（三透镜 `arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`；仅因开放 P1 `F-01`）
  - 机器复核：`codist.review check reviews/D-59a3c8c5b3614827821112e6b64f2102.json --root . --blast --json` 退出码 **`0`**（`records="ok"`，证据 `run/workers/9b90f6a4ec7b47ad883e5f0e8bf46107/08-review-check.out`，SHA-256 `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00`）

### 3.1 评审发现与开放 P2 清单

| 编号 | 级别与状态 | 文件与行 | 现象与处置说明 |
|---|---|---|---|
| `F-01` | `P1`（`open`，`BIZ_WIRING_MISSING`，**本轮提争议 `argue_pending`**） | `src/codist/supervisor.py:343` | 评审指出 `SupervisorCli._run` 仅在 `caller_from_env() is not None` 时调用 `SupervisorLeaseGuard(root).authorize("run", caller)`，无 `CODIST_SUPERVISOR_*` 凭据时会进入 `loop.run`。该行为为已验收关闭的 `DRW-0039` 既定边界（守护进程启动入口 `scripts/supervisor_watch.py:85` 与 `tests/test_supervisor_wake.py` 7 处用例均不带租约环境变量启动 `supervisor run`，且 `AC-206/c1` 约束的是换图/交接/裁决管理命令）。 |

- **开放 P2 清单**：**无**（`0` 条开放 P2）。

---

## 4. 可执行的下一步（请督导裁决）

1. **方案 A（推荐：驳回 `F-01` 争议 / 明确 `supervisor run` 属守护启动入口）**：
   - 确认 `supervisor._run` 保留 `if caller_from_env() is not None` 为既定设计（非 `AC-206/c1` 换图/交接/裁决命令，且 `scripts/supervisor_watch.py:85` 与 `tests/test_supervisor_wake.py` 依赖无环境变量拉起守护进程）；
   - 督导可按争议裁决 `F-01` 为 `dismissed`（或重派并在 `code-bundle` 中以 `HEAD` 为基线仅审 `DRW-0030/T01` 尚未提交的两份文件 `src/codist/supervisor_lease.py` 与 `tests/test_supervisor_handover.py`，并在 `scope_note` 中明示 `src/codist/supervisor.py` 已由 `DRW-0039` 验收提交、`_run` 启动入口有意保留无凭据自启）。
2. **方案 B（若督导确需让 `supervisor run` 也无条件要求预绑租约）**：
   - 请通过独立修补图或扩大写集，同时纳入 `src/codist/supervisor.py`、`scripts/supervisor_watch.py` 与 `tests/test_supervisor_wake.py`（及其他调用 `supervisor run` 的夹具），再改造 `_run` 与对应启动/测试夹具。

---

## 5. 纪律核对

- 未修改 `src/codist/supervisor.py`、`src/codist/supervisor_lease.py`、`tests/test_supervisor_handover.py`、`tests/test_supervisor_queue.py`、`tests/test_supervisor_budget.py`、`tests/test_supervisor_lease_guard.py` 及任何禁写集文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json` 等；`reviews/D-59a3c8c5b3614827821112e6b64f2102.json` 仅由 `codist.review run` 生成）。
- 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收。
