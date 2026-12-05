STATUS: done

# DRW-0039/T01 施工报告：`READY_TO_ACCEPT`（Dispatch `D-b76e888df31a48ec89563489067d16a1` / Run `e1e9f76f05654e65acb920b3408e2a13`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（夹具环境隔离已补齐、模拟在线督导验证全绿且零等待、八条注册门与 `codist.arch check` 在继承 `CODIST_LIVE_PROBE=1` 环境下全部通过、同派发 baseline 评审已落盘且 **P0=0 / P1=0 / 开放 P2=0**）。
- **C-08 在督导内「先失败再挂起」的真实根因定位**：
  - `run/supervisor/ops.jsonl` 记录上一轮验收重跑 `C-08` 时输出 `.....F` 后超时退出（`exit_code=4294967295`），失败位于第 6 条用例 `DaemonClosedLoop.test_daemon_extend_keeps_running_and_accepts`，挂起位于第 7 条用例 `DaemonClosedLoop.test_daemon_independent_cli_kill_reclaims_real_process_tree`。
  - **根因**：常驻督导进程环境带有 `CODIST_LIVE_PROBE=1`，子进程导入 `codist.channel_adapter` 时将 `_default._live_probe` 初始化为 `True`；`tests/test_supervisor_budget.py` 的 `DaemonClosedLoop` 缺少 `setUp` 隔离（既未屏蔽 `channel_adapter._default._live_probe` / `CODIST_LIVE_PROBE`，也未清除继承的 `CODIST_SUPERVISOR_*` 和屏蔽 `Path.home`），导致对无限循环离线挡板 `live_worker.py` 执行真实探针（单次 45s × 3 次 + 13s 退避 = 148s/用例），先打红第 6 条再卡死第 7 条；此外重启路径 `supervisor.main(["run", ...])` 也未在隔离临时运行根里显式建租约。
- **核心核验数据**：
  - `src/codist/supervisor.py` 实测行数：**`384` 行**（上限 `<= 400`，本轮零改动，严格 fail-closed、无任何 `allow_unleased` 旁路）。
  - 既有测试断言：**零改动**（仅补齐夹具环境与租约运行根隔离）。
  - 真实运行目录自查：`~/.codist` 目录仅剩 `['agents.json']`（无 `runtime/`、无 `lease.json`、无临时目录）；仓库工作树 `lease.json` 扫描结果 `[]`。

---

## 2. 夹具隔离改动与模拟在线督导验证

### 2.1 三处测试文件隔离核查与改动

- **`tests/test_supervisor_queue.py`**（`QueueFixture.setUp`，既有断言零改动）：
  - 保持在临时目录 `self.home = base / "home"`（位于 `self.root` 外）通过 `SupervisorLeaseGuard(self.root, codist_home=self.home, ...).bind(...)` 建租约并写入 `CODIST_HOME=str(self.home)`。
  - 新增隔离：先以 `patch.dict(os.environ, {}, clear=False)` 弹出所有继承的 `CODIST_SUPERVISOR_*` 与 `CODIST_LIVE_PROBE`；将 `channel_adapter._default._live_probe` 置 `False`；将 `Path.home` 置为抛出 `AssertionError("real home accessed")`，确保绝不触碰真实运行目录。
- **`tests/test_supervisor_budget.py`**（既有断言零改动）：
  - `SupervisorCli.setUp` / `SoftBudget.setUp` / `Breaker.setUp`：在既有临时 `CODIST_HOME=str(self.home)` 与 `Path.home` 守卫基础上，弹出所有继承的 `CODIST_SUPERVISOR_*` 与 `CODIST_LIVE_PROBE`；`Breaker.setUp` 额外将 `channel_adapter._default._live_probe` 置 `False`。
  - `DaemonClosedLoop`：新增 `setUp`，弹出所有继承的 `CODIST_SUPERVISOR_*` 与 `CODIST_LIVE_PROBE`、将 `channel_adapter._default._live_probe` 置 `False`、将 `Path.home` 置为抛出 `AssertionError("real home accessed")`；第 1346 行重启路径 `supervisor.main(["run", "--root", str(fx_rs.root), "--max-ticks", "1"])` 改在 `patch.dict(os.environ, self._bind_lease_env(fx_rs, "daemon-restart-session"))` 下运行（独立临时 `CODIST_HOME` 外租约）；`_bind_lease_env` 仍为每次调用在 `TemporaryDirectory()` 下建仓外临时运行根。
- **`tests/test_supervisor_lease_guard.py`**（检查确认，无需改动）：
  - 已具备临时运行根 `self.home = base / "codist_home"`（仓外）、`CODIST_HOME=str(self.home)`、`Path.home` 拒绝访问守卫、清除全部 `supervisor_lease.ENV_KEYS`，且不导入/触发 `channel_adapter`。

### 2.2 模拟「有督导在线」隔离验证

- **验证方式**：清除 `CODIST_HOME` 使默认运行目录生效，在默认 `~/.codist/runtime/<project_slug>/lease.json` 预置一份真实租约并**独占锁住** `~/.codist/runtime/.lease.lock`（`msvcrt.LK_NBLCK`），同时向子进程注入 `CODIST_LIVE_PROBE=1` 及全部 `CODIST_SUPERVISOR_*`（指向该在线租约），依次执行三个测试模块，随后校验默认 `lease.json` 字节未变并在 `finally` 中释放锁、彻底删除 `~/.codist/runtime`。
- **实测结果（全绿且零等待）**：
  - `python -X utf8 -m unittest tests.test_supervisor_lease_guard`：退出码 **`0`**，耗时 **`0.81s`**（`Ran 3 tests in 0.289s`, `OK`）
  - `python -X utf8 -m unittest tests.test_supervisor_queue`：退出码 **`0`**，耗时 **`4.14s`**（`Ran 12 tests in 3.449s`, `OK`）
  - `python -X utf8 -m unittest tests.test_supervisor_budget`：退出码 **`0`**，耗时 **`24.58s`**（`Ran 15 tests in 24.156s`, `OK`）
  - 默认租约未被触碰：`real_lease_untouched=True`（SHA-256 `5b1cc241efd327d6b43a4db72129350823e477b91a5e4ae270fcb500d5874770`）；清理后 `~/.codist` 目录项：`['agents.json']`。

---

## 3. 注册门与实测证据

### 3.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_lease_guard | 1 | run/01-C-01.out | 9ec84ef5eb4c26b24f6ea45d552f581c9a608adcfa63b2932436f257eeb11605 |

> 红证说明：严格沿用上一轮改前捕获的 `dispatch/DRW-0039/T01/run/01-C-01.out`（`1,179` 字节，mtime `1795815509.8078196`，字节与修改时间均未变动），并原样镜像至 `run/workers/e1e9f76f05654e65acb920b3408e2a13/01-C-01.out`。

### 3.2 全部八条注册门与架构检查汇总（`run/workers/e1e9f76f05654e65acb920b3408e2a13/gate-results.json`）

> 以下 `C-02`–`C-08` 均在**未清除 `CODIST_LIVE_PROBE=1`** 的继承督导环境下实测执行。

| 门禁 | 意图 | 命令 | 退出码 | 证据文件（Run 目录 / Dispatch 目录） | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_lease_guard | 1 | `run/01-C-01.out` | `9ec84ef5eb4c26b24f6ea45d552f581c9a608adcfa63b2932436f257eeb11605` |
| C-02 | green | {python} -m unittest tests.test_supervisor_lease_guard | 0 | `02-C-02.out` / `run/02-C-02.out`（0.80s） | `1487d1374d7f860b8a3fd89a445b46a1468da02245c3a718cac839fb91503499` |
| C-03 | green | {python} -m unittest tests.test_supervisor_queue.QueueOrder.test_three_drawings_in_order | 0 | `03-C-03.out` / `run/03-C-03.out`（1.02s） | `ea37ea197d4ddfe11c36121232f4e6f7c8520274b1814f44dd6b1ab12f38e57a` |
| C-04 | green | {python} -m unittest tests.test_supervisor_queue.QueueOrder.test_dependency_inversion_rejected | 0 | `04-C-04.out` / `run/04-C-04.out`（0.69s） | `ed57da709a0e0a6ea940067519dc87b09f70e3aa29787409678a9af62aa02217` |
| C-05 | green | {python} -m unittest tests.test_supervisor_queue.RepairStack.test_pop_back_to_main | 0 | `05-C-05.out` / `run/05-C-05.out`（0.92s） | `2206e17fa21efa4d689c35913a3e391e7ed27add0f3a0f20763d4ef4e9054e95` |
| C-06 | green | {python} -m unittest tests.test_supervisor_queue.Delegation.test_stage_delegation_advances_and_missing_blocks_confirm | 0 | `06-C-06.out` / `run/06-C-06.out`（1.08s） | `26605e21da356941ce4810e7dc979f84879ea2b31ae79992c438258015e21475` |
| C-07 | green | {python} -m unittest tests.test_supervisor_queue.QueueExhausted.test_milestone_coverage_gates_stage_close | 0 | `07-C-07.out` / `run/07-C-07.out`（0.95s） | `c572254b128c9ad5cef88fae5841af2c6b216de13f50bf50fd65f91c5bc748d0` |
| C-08 | green | {python} -m unittest tests.test_supervisor_budget | 0 | `08-C-08.out` / `run/08-C-08.out`（22.36s） | `83b9deab30902d378772e85d3f9bd554e694e3425510bb4865597c4f89f1d1e9` |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --json | 0 | `09-arch-check.out`（`findings=[]`，1.89s） | `79324ffb9c7e7bd6610b67774e380893408d74f7ad1525be602470975113ddbf` |

---

## 4. 受审束与同派发 baseline 评审详情

- **为何本轮必须重跑评审（按协议说明）**：
  1. 本轮修改了写集内的 `tests/test_supervisor_queue.py` 与 `tests/test_supervisor_budget.py`，导致文件 SHA-256、`task.diff` 与 `code-bundle.json` 字节均已更新；
  2. `codist.worker._round_report` 与 `codist.submit._report` 强约束 `@2` 评审报告必须绑定当前 `dispatch_id=D-b76e888df31a48ec89563489067d16a1` 及最新 `code-bundle.json` 哈希，否则收尾核验将报 `no @2 report binds this dispatch and task`。
- **受审束（已校验并绑定）**：
  - `dispatch/DRW-0039/T01/task.diff`：`25,633` 字节，SHA-256 `644f607ba5f1ee7b7f7bb2ca3fa453ed3e8a75001f7854cc4a63b331d5b8ecff`
  - `dispatch/DRW-0039/T01/code-bundle.json`：`3,968` 字节，SHA-256 `ff6a30232a1f7724b836444dde3ee2ce7abcb4e2b3c73db61f68a1740bed8538`（`at = 2026-11-28T06:41:10+08:00`；`changed = declared = ["src/codist/supervisor.py", "tests/test_supervisor_budget.py", "tests/test_supervisor_lease_guard.py", "tests/test_supervisor_queue.py"]`，`undeclared = []`）
- **评审运行与产出**：
  - 命令：`python -X utf8 -m codist.review run --root . --type code --task DRW-0039/T01 --dispatch-id D-b76e888df31a48ec89563489067d16a1 --self-review-round 1 --at 2026-11-28T06:41:10+08:00 --report reviews/D-b76e888df31a48ec89563489067d16a1.json --json`
  - 运行日志：`run/workers/e1e9f76f05654e65acb920b3408e2a13/10-review-run-1.out`（退出码 `0`，SHA-256 `0599408f9550080463711f969db622d20ac397e06acd121aef0e25aa6fab6b66`）
  - 评审记录：`reviews/D-b76e888df31a48ec89563489067d16a1.json`（SHA-256 `a89d1184566e4d452d67f0426ff56f180afcc953b23e475289d1be549db9e3d4`）
  - 透镜原答：`dispatch/DRW-0039/T01/review-runs/D-b76e888df31a48ec89563489067d16a1/1/lens-answer.json`（`2,708` 字节，SHA-256 `7b24f8f693e0daa729095df7c547ba12a6f4b6957f015a049069126aaac8d70f`）
  - 通道：`priority=1 codex/custom/gpt-6.2-astra`（`effort=high`，探针 `ok=true` `latency_ms=13000`，无回退）
  - 计数与结论：**P0 = `0`，P1 = `0`，开放 P2 = `0`**，结论 **`pass-with-notes`**（三透镜 `arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`）
  - 复核：`codist.review check --root . --report reviews/D-b76e888df31a48ec89563489067d16a1.json --json` 退出码 `0`（`records=ok`）；`codist.code_bundle.verify_bundle` 通过。

---

## 5. 开放 P2 清单与纪律核对

- **开放 P2 清单**：**无**（`findings = []`，开放 P2 = `0`）。
- **禁写集与纪律核对**：
  - 仅修改写集内两处测试夹具（`tests/test_supervisor_queue.py`、`tests/test_supervisor_budget.py`），未触碰 `src/codist/supervisor_lease.py`、`src/codist/supervisor_wake.py`、`src/codist/supervisor_queue.py`、`tests/test_supervisor_handover.py`、`.codist/agents.json`、`prd/`、`arch/`、`drawings/`、`ledger/`、`run/supervisor/`、`dispatch/**/dry-run.md` 及既有 `reviews/*` 文件（`reviews/D-b76e888df31a48ec89563489067d16a1.json` 仅由 `codist.review run` 工具发布）。
  - 真实运行目录自查：`~/.codist` 仅含 `['agents.json']`，无遗留租约或临时目录；仓库内无 `lease.json`。
  - 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收，交由督导核验收口。
