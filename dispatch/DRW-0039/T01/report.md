STATUS: blocked

# DRW-0039/T01 施工报告：`propose(continue)`（Dispatch `D-f0d26a160a9043e6843c6b1d31118f70` / Run `9e83b95861924a85b33afbd700285510`）

## 1. 结论摘要

- **收尾状态**：**`propose(continue)`**（已落盘 `run/workers/9e83b95861924a85b33afbd700285510/terminal.json`，`terminal_state = "propose_pending"`；未写 `STATUS: done`）。
- **代码、测试与门禁已全部完成并全绿**：
  - `src/codist/supervisor.py`（实测 **`384`** 行，上限 `<= 400`，较改前净减 2 行）：彻底删除 `SupervisorLeaseGuard.authorize_cli` 的 `allow_unleased` 参数与无租约放行分支（`src/codist/supervisor.py:78-79`），删除 `SupervisorCli._intervene`（`:297`）与 `SupervisorCli._queue`（`:319`）的 `allow_unleased=True`。督导管理命令现为无条件 fail-closed，无任何旁路开关。
  - `tests/test_supervisor_lease_guard.py`（新建）：覆盖无租约且无环境变量调用 `queue add`、`queue drop`、`intervene` 与直接 `authorize_cli`（全部非 0 退出 `2`、拒收码 `E_SCOPE_DRIFT`、记 `capability.denied`、零 `dispatch.*` 事实、零 `lease.json`、验证 `allow_unleased` 参数不存在）、非法/仓内 `CODIST_HOME` 触发 `E_FIELD_OUT_OF_RANGE`（`W-01.negative.error_code`），以及显式建租约后的正常放行路径。
  - `tests/test_supervisor_queue.py`（仅改 `QueueFixture.setUp` 补建仓外租约，**既有断言零改动**）。
  - `tests/test_supervisor_budget.py`（仅改 `SoftBudget` 与 `DaemonClosedLoop` 三处夹具补建仓外租约，含真实子进程路径，**既有断言零改动**）。
  - 全部 8 条注册门（`C-01` red `exit=1` 改前捕获；`C-02`..`C-08` green 全 `exit=0`）、`codist.arch check arch/ARCH-0001.md --json`（`exit=0`, `findings=[]`）以及 10 个相邻回归模块（**`137`** 条用例全绿、`exit=0`）均通过；工作树内零 `lease.json`。
- **唯一阻塞项（`propose(continue)` 理由）**：
  - 按派发要求连续 3 次执行 `codist.review run --root . --type code --task DRW-0039/T01 --dispatch-id D-f0d26a160a9043e6843c6b1d31118f70 --self-review-round 1 --report reviews/D-f0d26a160a9043e6843c6b1d31118f70.json --json`，均卡在**评审双通道输出协议/长度上限**（均属本任务禁写/写集外的通道与评审适配器范围），未能落盘 `reviews/D-f0d26a160a9043e6843c6b1d31118f70.json`：
    1. 第 1 次尝试（`task.diff` 44,234B，含未提交的 `DRW-0030/T01` 整段 diff）：`priority=1 codex/custom/gpt-6.2-astra` 探针通过但执行返回 `terminal=failed error=receipt_unverifiable exit=0`；`priority=2 agy/google/gemini-4-carbon` 返回 `terminal=rejected error=E_FIELD_OUT_OF_RANGE`（prompt 超长）。
    2. 第 2 次尝试（将 `task.diff` 缩为仅含 `DRW-0039/T01` 相对 `DRW-0030/T01` 终版的精准 diff，20,779B）：`priority=1 codex/custom/gpt-6.2-astra` 仍返回 `terminal=failed error=receipt_unverifiable exit=0`；`priority=2 agy/google/gemini-4-carbon` 返回 `verified_output: bytes=104 JSON 缺少 lenses 对象（顶层键=['request_hash', 'state']）`（agy 仅输出尾部回执、未输出 `lenses` JSON）。
    3. 第 3 次尝试（同 20,779B 受审束，日志已落盘 `run/workers/9e83b95861924a85b33afbd700285510/11-review-run-1.out`）：`priority=1 codex/custom/gpt-6.2-astra` 运行约 9 分钟后返回 `terminal=terminal_state_unverifiable error=terminal_state_unverifiable exit=0`（stdout JSONL 流超扫描上限）；`priority=2 agy/google/gemini-4-carbon` 再次返回 `bytes=104 JSON 缺少 lenses 对象（顶层键=['request_hash', 'state']）`。
  - 依硬规矩（未落盘有效评审不得写 `STATUS: done`、不得手造评审记录、不得改动写集外的 `channel_adapter.py`/`review_channel.py`/`.codist/agents.json`），本轮以 `propose_pending` 收尾，交由督导重跑/修复评审通道或续派完成评审落盘。

---

## 2. 注册门与实测证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_lease_guard | 1 | run/01-C-01.out | 9ec84ef5eb4c26b24f6ea45d552f581c9a608adcfa63b2932436f257eeb11605 |

> 红证说明：在改动 `src/codist/supervisor.py` 之前实跑捕获，失败用例为 `tests.test_supervisor_lease_guard.FailClosed.test_unleased_queue_cli_rejected`（`AssertionError: 0 != 2 : unleased queue add must fail closed, got code=0`）。`dispatch/DRW-0039/T01/run/01-C-01.out` 修改时间严格早于 `src/codist/supervisor.py`，事后零覆盖，并按字节镜像至 `run/workers/9e83b95861924a85b33afbd700285510/01-C-01.out`。

### 2.2 全部八条注册门汇总（`run/workers/9e83b95861924a85b33afbd700285510/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_lease_guard | 1 | run/01-C-01.out | 9ec84ef5eb4c26b24f6ea45d552f581c9a608adcfa63b2932436f257eeb11605 |
| C-02 | green | {python} -m unittest tests.test_supervisor_lease_guard | 0 | run/02-C-02.out | 01d94009e5d07ed03b2114ce05b3f11d22e61c4398b331e75d0c1e0aad22798c |
| C-03 | green | {python} -m unittest tests.test_supervisor_queue.QueueOrder.test_three_drawings_in_order | 0 | run/03-C-03.out | b86186d10d90a2bcf13d49f9c663247d1d412ce99f081d9cf7dfd60d26b38e3b |
| C-04 | green | {python} -m unittest tests.test_supervisor_queue.QueueOrder.test_dependency_inversion_rejected | 0 | run/04-C-04.out | 4c502d8bd9921e5403fb273f2caea3cd2c081a2b02ad4ab20e031422b7299610 |
| C-05 | green | {python} -m unittest tests.test_supervisor_queue.RepairStack.test_pop_back_to_main | 0 | run/05-C-05.out | fec2dc2162d9118c723a65382f66d5d541b2cf710000423551aa9e82f7b58d74 |
| C-06 | green | {python} -m unittest tests.test_supervisor_queue.Delegation.test_stage_delegation_advances_and_missing_blocks_confirm | 0 | run/06-C-06.out | 61b05f8bd8787c6ad7e383e2aa2bace120a2cd685d773c7052e14cd1c191d6cd |
| C-07 | green | {python} -m unittest tests.test_supervisor_queue.QueueExhausted.test_milestone_coverage_gates_stage_close | 0 | run/07-C-07.out | eb85dbc7f9fc5950c27280f25dacd0642a6b5be73e69a925f94687a0fa0737ae |
| C-08 | green | {python} -m unittest tests.test_supervisor_budget | 0 | run/08-C-08.out | 608cdb09379c254dce5e42a080135605647d74339ebe2b04a0f2c6443f19538e |

### 2.3 架构检查与相邻模块回归

- **`codist.arch check arch/ARCH-0001.md --json`**：退出码 **`0`**，`findings`: **`[]`**；证据 `run/workers/9e83b95861924a85b33afbd700285510/09-arch-check.out`（SHA-256 `79324ffb9c7e7bd6610b67774e380893408d74f7ad1525be602470975113ddbf`）。
- **相邻回归模块（10 个模块，共 `137` 条测试全部 `OK`）**：退出码 **`0`**；证据 `run/workers/9e83b95861924a85b33afbd700285510/10-adjacent-regression.out`（SHA-256 `3b7bb64efc8a792902521d582fd3d4ed7232b95a2c4354ca1c3e862168655b65`）：
  - `tests.test_supervisor_lease_guard`、`tests.test_supervisor_handover`、`tests.test_supervisor_queue`、`tests.test_supervisor_loop`、`tests.test_supervisor_wake`、`tests.test_supervisor_preview`、`tests.test_supervisor_briefs`、`tests.test_delegation_anchor`、`tests.test_code_capability_trace`、`tests.test_capability_claim_binding`。
- **仓库工作树内 `lease.json` 扫描**：`[]`（0 个文件）。

---

## 3. 行数与修改点明细（既有断言零改动）

- **`src/codist/supervisor.py` 实测行数**：**`384` 行**（上限 `<= 400`，净减 2 行）：
  - `L78-L79`：`SupervisorLeaseGuard.authorize_cli` 删除 `allow_unleased: bool = False` 参数及 `if allow_unleased and ...: return None` 分支，返回类型收紧为 `supervisor_lease.LeaseRecord`。
  - `L297`：`SupervisorCli._intervene` 删除 `allow_unleased=True`。
  - `L319`：`SupervisorCli._queue` 删除 `allow_unleased=True`。
- **`tests/test_supervisor_queue.py`（仅补建租约，既有断言零改动）**：
  - `L37-L51`（`QueueFixture.setUp`）：将临时 `self.home = base / "home"` 迁至项目工作树 `self.root = base / "project"` 之外，并通过 `supervisor.SupervisorLeaseGuard(self.root, codist_home=self.home, ...).bind("fixture-queue-session", now=NOW)` 建立仓外租约，将 `CODIST_HOME` 与四项 `CODIST_SUPERVISOR_*` 注入测试环境。
- **`tests/test_supervisor_budget.py`（仅补建租约，既有断言零改动）**：
  - `L413-L431`（`SoftBudget` 新增 `_leases` 与 `_lease_env(root)`）：按目标项目根延迟绑定仓外租约（对 `self.root`、`idle_root`、`corrupt_root` 分别分配独立 `session_id`）。
  - `L466-L474`（`SoftBudget._intervene_cli`）：按 `--root` 解析目标根，在 `patch.dict(os.environ, lease_env)` 下调用 `supervisor.main(["intervene", *argv])`。
  - `L1189-L1206`（`DaemonClosedLoop` 新增 `_bind_lease_env(fx, session_id)`）：创建仓外临时 `CODIST_HOME`，复制 `agents.json` 并绑定 `fx.root` 仓外租约。
  - `L1245`（`DaemonClosedLoop.test_daemon_extend_keeps_running_and_accepts`）：在 `patch.dict(os.environ, self._bind_lease_env(fx, "daemon-extend-session"))` 下调用进程内 `supervisor.main(["intervene", ...])`。
  - `L1547-L1548`（`DaemonClosedLoop.test_daemon_independent_cli_kill_reclaims_real_process_tree`）：将 `_bind_lease_env(fx, "daemon-kill-session")` 注入真实子进程 `python -X utf8 -m codist.supervisor intervene ...` 的环境变量。
- **补充说明（拒绝码口径）**：无租约且无环境变量调用 `queue add/drop`、`intervene` 时，禁改文件 `src/codist/supervisor_lease.py:389` 与 `tests/test_supervisor_handover.py:216,415` 的既有权威拒收码为 `E_SCOPE_DRIFT`；`tests/test_supervisor_lease_guard.py` 如实断言该路径返回退出码 `2` + `E_SCOPE_DRIFT` + `capability.denied` + 零 `dispatch.*` 事实，并额外覆盖非法/仓内 `CODIST_HOME` 经同一 CLI 守卫返回 `E_FIELD_OUT_OF_RANGE`（对应 `W-01.negative.error_code`）。

---

## 4. 受审束与本轮评审状态

- **受审束（已校验通过）**：
  - `dispatch/DRW-0039/T01/task.diff`：`20,779` 字节，SHA-256 `9df235ce274151253b98ac03e776edd7137831e17feed681ce9187116bbcedd0`
  - `dispatch/DRW-0039/T01/code-bundle.json`：`4,458` 字节，SHA-256 `6d7e637f6753a431fb211524453c52875f5f8bff50d4563f440b5105c5967255`（`changed = declared = ["src/codist/supervisor.py", "tests/test_supervisor_budget.py", "tests/test_supervisor_lease_guard.py", "tests/test_supervisor_queue.py"]`，`undeclared = []`）
- **本轮评审记录**：
  - 预期路径：`reviews/D-f0d26a160a9043e6843c6b1d31118f70.json` — **未落盘（`review.status = attempted`）**
  - `mode`：`baseline`（`round=1`，连续尝试 3 次均失败退出码 `2`；末次运行日志 `run/workers/9e83b95861924a85b33afbd700285510/11-review-run-1.out`，SHA-256 `aab6f924deb6d2bf3267b0b56d857c4ae012c2c0e996389cbc57a67483251b18`）
  - 计数与结论：因双评审通道均未返回合规结构化作答，无有效评审报告（未产出 P0/P1/P2 计数与结论）。
- **开放 P2 清单**：未产出评审报告，无本轮开放 P2 清单。

---

## 5. 禁写集遵守与下一步建议（`propose(continue)`）

- **禁写集与纪律**：未修改 `supervisor_lease.py`、`supervisor_wake.py`、`supervisor_queue.py`、`tests/test_supervisor_handover.py`、`.codist/agents.json`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`run/supervisor/`、`dispatch/**/dry-run.md`；未执行任何 Git 写操作。
- **建议督导执行的下一步**：
  1. 在当前已验证全绿的工作树与 `dispatch/DRW-0039/T01/code-bundle.json` 基础上，排查 `codex/custom/gpt-6.2-astra` 评审回执格式（`receipt_unverifiable` / `terminal_state_unverifiable`）及 `agy` 回退通道未返回 `lenses` 对象（仅回 `{"request_hash","state"}`）的通道提示词/解析问题；
  2. 通道恢复后直接续派/补跑 `codist.review run --type code --task DRW-0039/T01 --dispatch-id <new-dispatch-id> --self-review-round 1`，待 baseline 评审 P0/P1 清零后即可验收收口并弹回 `DRW-0030`。
