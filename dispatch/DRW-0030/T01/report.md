STATUS: blocked

# DRW-0030/T01 施工报告：`propose(repair)`（Dispatch `D-3553606412b545aea427ff378c4cc527` / Run `79c609907b0d4f14bdadfd85412452df`）

## 1. 结论摘要

- **收尾状态**：**`propose(repair)`**（已落盘 `run/workers/79c609907b0d4f14bdadfd85412452df/terminal.json`，`terminal_state = "propose_pending"`）。
- **已交付且全部通过的实现与验证**：
  - 新建 `src/codist/supervisor_lease.py`（`io` 层，**`397` 行** `<= 400`，零 `service`/`cli` 反向依赖、零墙钟调用）：仓外 `$CODIST_HOME/runtime/<项目>/lease.json` 原子落盘（同目录临时文件 + `fsync` + 原子替换）、拒绝符号链接/reparse point/硬链接、禁止租约落入项目工作树、跨项目运行时锁保护单会话限单项目（`E_FIELD_OUT_OF_RANGE` 且原项目租约逐字节不变）、`epoch` 严格单调递增、`bind` 禁覆写已有活动租约、`rotate` 强校 `expected_epoch` 与可选 `current_lease_key`、`lease_key` 常量时间核验且永不泄漏到账本/错误/日志/`repr`，拒绝统一经 `ledger_store` 追加 `capability.denied`。
  - 修改 `src/codist/supervisor.py`（`cli` 层，先腾再增，**`386` 行** `<= 400`，零新增 CLI 开关、全部既有 `add_parser`/`add_argument` 保持显式原样，`docs/capability-baseline.json` 488 项与冻结摘要零漂移）：新增 `SupervisorLeaseGuard`（`authorize` 与 `authorize_cli` 默认均 fail-closed），并接入 `queue add/drop`、`intervene` 与显式 caller 的 `run`。
  - 新建 `tests/test_supervisor_handover.py`（`488` 行）：覆盖 `AC-206/c1`、`AC-206/c2`、`W-01`、`W-02`、仓内 `CODIST_HOME` 拒收、链接/损坏租约 fail-closed、并发同 `session_id` 跨项目竞争、`bind` 禁覆写与 `rotate` 强校 `expected_epoch`。
  - 全部 3 条注册门（`C-01` red、`C-02` green、`C-03` green）、`codist.arch check`（`findings=[]`）与全部 11 个相邻回归模块（含 `test_supervisor_queue`、`test_supervisor_budget`、`test_code_capability_trace`、`test_capability_claim_binding`）均退出 `0`；仓库工作树内**零** `lease.json`。
- **唯一阻塞项（`propose(repair)` 理由）**：
  - 第 2 轮 delta 评审（`reviews/D-3553606412b545aea427ff378c4cc527-r2.json`）已关闭 `F-02`（P2 → `resolved`，开放 P2 为 **`0`** 条），仅余 **`F-01`（P1，`BIZ_AC_MISMATCH`）**：评审要求 `SupervisorCli._queue`（`src/codist/supervisor.py:321`）与 `SupervisorCli._intervene`（`src/codist/supervisor.py:299`）在**无 `lease.json` 且无 `CODIST_SUPERVISOR_*` 环境变量**的全新项目上也必须无条件拒收（不能传 `allow_unleased=True`）。
  - 但仓库内两份既有回归测试（**均不在 T01 声明写集内，且任务指导明令禁止修改既有测试**）在无 `lease.json`、无租约环境变量条件下直接调用上述 CLI 并断言退出码 `0`：
    1. `tests/test_supervisor_queue.py:85`（`QueueFixture.run_cli` 驱动 `queue add`/`queue drop` 全部队列用例）；
    2. `tests/test_supervisor_budget.py:449,1203,1506`（`SoftBudget._intervene_cli` 与 `DaemonClosedLoop` 含真实子进程 `python -m codist.supervisor intervene`）。
  - 若在 T01 写集内强行删除 `allow_unleased=True`，上述两份既有回归会立即爆红；若保留 `allow_unleased=True`，`F-01` 保持 P1 open 无法清零。按硬规矩（worker 只申请、不自裁、不碰写集外测试），特提 `propose(repair)` 请督导裁定。
- **preflight 说明**：`codist.next --preflight --json` 报三条上游 pin 缺口（`ARCH`、`PRD`、`里程碑→PRD`），属图纸侧待对齐，本任务不处理。
- **约束遵守**：未修改任何禁写集文件（未动 `supervisor_wake.py`/`supervisor_queue.py`/`supervisor_loop.py`/`ledger_core.py`/`ledger_shapes.py`、图纸、账本、注册表、既有用例断言）；未执行任何 Git 写操作。

---

## 2. 注册门与实测证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |

### 2.2 全部三条注册门汇总（`run/workers/79c609907b0d4f14bdadfd85412452df/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |
| C-02 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 0 | run/02-C-02.out | 510f2cbdc60d908b6e41cb3b0dd9b683c33c8365172ffa4818c9f2bae0f76f37 |
| C-03 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_same_session_second_project_rejected | 0 | run/03-C-03.out | 44e7188ec1c14f3eba72c65c54072611644a74c36b1271325b91006e9007fce5 |

> 说明：`C-01` 红证在任何 `src/` 改动之前实跑捕获（真实 `AssertionError: 0 != 2`，非 `ImportError`），落盘 `dispatch/DRW-0030/T01/run/01-C-01.out` 并按字节镜像至 `run/workers/79c609907b0d4f14bdadfd85412452df/01-C-01.out`，事后零覆盖。

### 2.3 架构检查与相邻模块回归

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，`findings=[]`（仅含既有的施工期 `W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED` 告警）；证据 `run/workers/79c609907b0d4f14bdadfd85412452df/04-arch-check.out`（SHA-256 `79324ffb9c7e7bd6610b67774e380893408d74f7ad1525be602470975113ddbf`）。
- `tests.test_supervisor_handover` 全量（3/3 OK）：退出码 **`0`**；证据 `run/workers/79c609907b0d4f14bdadfd85412452df/05-handover-full.out`（SHA-256 `7c28b92e3acede952d5bd272329df475113c99c21a28480bf8917db3c5aff9c4`）。
- 相邻模块回归（清除会话继承的 `CODIST_LIVE_PROBE=1` 后离线实跑全部 11 模块）：总退出码 **`0`**；证据 `run/workers/79c609907b0d4f14bdadfd85412452df/06-adjacent-regression.out`（SHA-256 `68c9b821999e80d839e61e873d804005f37941176abac32f3740d50fb34fa360`）：
  - `tests.test_supervisor_handover` (`rc=0`), `tests.test_supervisor_queue` (`rc=0`), `tests.test_supervisor_budget` (`rc=0`), `tests.test_supervisor_loop` (`rc=0`), `tests.test_supervisor_wake` (`rc=0`), `tests.test_supervisor_preview` (`rc=0`), `tests.test_supervisor_briefs` (`rc=0`), `tests.test_ledger_capability_denied` (`rc=0`), `tests.test_ledger_handover_event` (`rc=0`), `tests.test_capability_claim_binding` (`rc=0`), `tests.test_code_capability_trace` (`rc=0`)。

### 2.4 模块实测行数与工作树零 `lease.json` 证明

| 模块 | 实测行数 | 上限 | 状态 |
|---|---|---|---|
| `src/codist/supervisor_lease.py` | `397` | `<= 400` | 合规（余量 3 行） |
| `src/codist/supervisor.py` | `386` | `<= 400` | 合规（余量 14 行） |

- **工作树内零 `lease.json` 证明**：
  1. 静态边界：`LeaseStore._assert_outside_repo()` 在每次 `read`/`bind`/`rotate` 与 `_pin_path` 前后均双向核验 `runtime_root` 及解析后真实路径与 `project_root` 互不包含（包含即拒 `E_FIELD_OUT_OF_RANGE`），且单测 `test_in_repo_codist_home_symlink_and_corrupt_lease_rejected` 实证 `CODIST_HOME=<project>/.codist` 被硬拒。
  2. 运行后全仓库扫描：`[p.as_posix() for p in Path('.').rglob('*') if p.name.casefold() == 'lease.json']` 实测返回 `[]`（零文件），同时 `test_supervisor_handover.py` 的每条用例均在隔离临时 `CODIST_HOME` 断言项目工作树内零 `lease.json` 且零 `lease_key` 字节泄漏。

---

## 3. 本轮受审束与评审记录

- **最新受审束（Round 2）**：
  - `dispatch/DRW-0030/T01/task.diff`：SHA-256 `09e08241bf84d5c0bf02bb7ae52ac7aec016364347448793d55369093c20129a`（`changed=["src/codist/supervisor.py","src/codist/supervisor_lease.py","tests/test_supervisor_handover.py"]`，`undeclared=[]`）
  - `dispatch/DRW-0030/T01/code-bundle.json`：SHA-256 `ef4abb5891388a36385021a1841f9d031700521ba0b317d2e972ac92bb3e6f11`（`code_bundle.verify_bundle` 通过）
- **评审记录**：
  - 第 1 轮（前报）：`reviews/D-3553606412b545aea427ff378c4cc527.json`（SHA-256 `0613859f76fb311643e3cf87fbcbaf49627e7d7c500a8a311141f2577d944e7c`，`mode=baseline`，`round=1`，`P0=0, P1=1, P2=1, P3=0`，`conclusion=fail`；`review check --blast` 退出码 `0`）
  - **第 2 轮（最终）**：`reviews/D-3553606412b545aea427ff378c4cc527-r2.json`（SHA-256 `9f4ee6bb3df115d7fb9055261873fef9dc602220cdd0913c0602977672a94139`）
    - `mode`：`delta`（`round=2`，`at=2026-11-28T05:23:42+08:00`，通道 `codex/custom/gpt-6.2-astra`）
    - 计数：**`P0=0, P1=1, P2=0 (开放 0；F-02 已 resolved), P3=0`**
    - 结论：**`fail`**（仅因开放 P1 `F-01`）
    - 机器校验：`codist.review check reviews/D-3553606412b545aea427ff378c4cc527-r2.json --blast --json` 退出码 **`0`**（`records="ok"`，证据 `run/workers/79c609907b0d4f14bdadfd85412452df/10-review-check-r2.out`）

### 3.1 评审发现逐条清单

| 编号 | 级别与状态 | 文件与行 | 现象与处置说明 |
|---|---|---|---|
| `F-01` | `P1`（`open`，`BIZ_AC_MISMATCH`） | `src/codist/supervisor.py:299,321`（报告 `path` 记 `supervisor_lease.py:80`） | `SupervisorLeaseGuard.authorize_cli` 默认已改为 `allow_unleased=False`（fail-closed），但 `SupervisorCli._queue` 与 `_intervene` 仍传 `allow_unleased=True` 以兼容写集外既有测试（`tests/test_supervisor_queue.py:85`、`tests/test_supervisor_budget.py:449,1203,1506`）；导致无租约且无 caller 环境变量的匿名 CLI 调用在 fresh project 上未被拒收。 |
| `F-02` | `P2`（`resolved`，`BREAK_FORBIDDEN_HIT`） | `src/codist/supervisor_lease.py:373` | Round 2 已修复并由评审确认 `resolved`：`bind()` 拒绝覆写已有活动租约（`E_SCOPE_DRIFT`/`conflict` + `capability.denied`），`rotate()` 强制要求 `expected_epoch`（除非 `takeover=True`）并支持核验 `current_lease_key`。 |

- **开放 P2 清单**：无（`0` 条开放 P2）。

---

## 4. `propose(repair)` 可执行的下一步（请督导裁定）

请在以下两条路径中择一裁定后重派：

1. **方案 A（推荐，彻底消除 `F-01`、无 R9 双路径）**：通过图纸修补/放宽写集，将 `tests/test_supervisor_queue.py` 与 `tests/test_supervisor_budget.py` 纳入写集（仅补租约夹具，不放宽既有用例断言）；随后在 `src/codist/supervisor.py` 删除 `_queue`/`_intervene` 的 `allow_unleased=True`（实现 100% 无条件 fail-closed），并完成第 3 轮 delta 复审（清零 `F-01`）后验收。
2. **方案 B（R9 过渡期裁定，保持现有测试零改动）**：督导对 `F-01` 做正式裁决（确认在既有测试夹具迁移至租约模式前，允许 `SupervisorCli._queue`/`_intervene` 在「无 `lease.json` 且无 caller 环境变量」时走 R9 过渡路径，并明确退役计划落在 `DRW-0030/T04` 或独立迁移修补单）。
