STATUS: blocked

# DRW-0030/T01 施工报告（第 3 轮）：`propose(repair)`（Dispatch `D-1b8ae9f55711484c9d7aa8f1bd1900b0` / Run `c8c92b4d64f04aa0876d6900c9bd9cef`）

## 1. 结论摘要

- **收尾状态**：**`propose_pending`**（已落盘 `run/workers/c8c92b4d64f04aa0876d6900c9bd9cef/terminal.json`，`terminal_state = "propose_pending"`）；向督导申请 **`propose(repair)`**。
- **阻塞根因（已实测复现，非假设）**：
  - 本轮要求把 `src/codist/supervisor.py` 的 `_run` 守卫改为**无条件判定**（任何路径不得出现「既无身份、也不查租约」的静默放行），且要求 `tests.test_supervisor_wake`（7 处无租约调用 `supervisor.main(["run", ...])`）**零改动通过**。
  - **但 `tests/test_worker_entry.py:33-36` 将测试夹具的 `CODIST_HOME` 设在项目工作树内部**：
    ```python
    self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
    self.home = self.root / "isolated-home"
    self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
    ```
  - `tests/test_supervisor_wake.py`（7 处 `supervisor.main(["run", ...])`：第 172、187、273、287、482、491、500 行）与 `tests/test_supervisor_briefs.py`（11 处 `supervisor.main(["run", ...])`，且将 `Path.home` mock 为抛 `AssertionError`）全部继承 `WorkerEntry` 夹具，运行时 **`CODIST_HOME == self.root / "isolated-home"`（严格位于 `--root` 工作树内）**。
  - 实测探针（`run/workers/c8c92b4d64f04aa0876d6900c9bd9cef/05-blocker-probe.out`）：
    - `CODIST_HOME_inside_root=True`
    - `supervisor_lease.LeaseStore(fx.root).read()` 当场拒收：`E_FIELD_OUT_OF_RANGE: /lease: lease storage must reside outside the project worktree under $CODIST_HOME/runtime`。
  - **逻辑互斥（四路穷尽，无法仅靠改写集内文件两全）**：
    1. **若 `_run` 严格调用 `LeaseStore.read()` / `bind()`（执行 `_assert_outside_repo()`）**：`tests.test_supervisor_wake`（7 处）与 `tests.test_supervisor_briefs`（11 处）立即全红（退出码 `2`、`E_FIELD_OUT_OF_RANGE`）。
    2. **若放宽 `_assert_outside_repo()` 允许写进 `self.root / "isolated-home"`**：直接违反 `REQ-180`、`DRW-0030` `must_not` 与 `done_when.fail`（"`lease.json` 被写进项目工作树而非仓外 `$CODIST_HOME/runtime/<项目>/`"），并破坏 `test_supervisor_lease_guard.py:211` 与 `test_supervisor_handover.py:393`。
    3. **若在 `CODIST_HOME` 落入工作树时跳过租约判定**：等同制造新的静默旁路（任意调用方设 `CODIST_HOME=<repo>/anything` 即可绕过 `_run` 守卫），直接违反本轮 §1/§2 硬约束。
    4. **若将租约重定向到 `$CODIST_HOME` 之外（如 `~/.codist` 或临时目录）**：违反 `REQ-180`（必须落在 `$CODIST_HOME/runtime/<项目>/lease.json`）、制造脑裂绕过（真督导租约在真实 `$CODIST_HOME`，恶意调用方设仓内 `CODIST_HOME` 查不到真租约）、且会触发 `test_supervisor_briefs` 的 `Path.home` 断言失败或污染宿主目录。
  - **对照先例（`DRW-0039`）**：上一张修补图 `DRW-0039`（提交 `f2faa156`）收紧 `queue` 与 `intervene` 时遇到了完全相同的问题，当时的合法解法正是**通过独立修补图扩大写集**，把 `tests/test_supervisor_queue.py:37-40` 的 `self.home` 挪出 `self.root`、在 `tests/test_supervisor_budget.py:1206` 为 `WorkerEntry` 另建仓外 `lease_home`。`tests/test_worker_entry.py`、`tests/test_supervisor_wake.py`、`tests/test_supervisor_briefs.py` 均不在 `DRW-0030/T01` 声明写集内，按硬规矩不得越权修改，故申请 **`propose(repair)`**。
- **附带回归边界提示（供修补图一次性对齐）**：
  - `tests/test_supervisor_loop.py:117-164`（`test_second_instance_rejected`，其 `CODIST_HOME` 已在仓外 `base / "home"`）另有三条约束：
    1. `proc1` 运行期间断言 `not (self.root / "ledger").exists()`（第 124 行）；
    2. `proc2` 在 `proc1` 存活时以无租约环境启动，断言错误码为 `E_SUPERVISOR_ALREADY_RUNNING`（第 130 行）且不改 `supervisor.lock`/`heartbeat.json`/`ops.jsonl`；
    3. `proc4` 被 `proc4.kill()` 强杀（`finally` 无法执行）后，`proc5` 以无租约环境启动断言退出 `0`（第 154–162 行）。
  - 这条边界在 `_run` 实现内**可以不改 `test_supervisor_loop.py` 优雅兼容**：`_run` 无身份引导时，若已有**非引导 Agent 会话租约**一律拒（`E_SCOPE_DRIFT` + `capability.denied`）；若已有 `bootstrap:*` 租约且 PID 存活则交 `SupervisorLoop.lock` 返回 `E_SUPERVISOR_ALREADY_RUNNING`；若为已死 PID 的 `bootstrap:*` 残留租约则在持有 `SupervisorLoop.lock` 后轮换覆盖，并在优雅退出 `finally` 中仅当 `lease_key` 仍匹配时释放。

---

## 2. 本轮未改文件与现状核验

- 本轮**零改动**源码、测试与任何禁写集文件；**零执行** Git 写操作；未发起无意义的重复 baseline 评审（沿用第 2 轮已落盘评审事实 `reviews/D-59a3c8c5b3614827821112e6b64f2102.json`：`mode=baseline`，`P0=0`、`P1=1`（`F-01`）、开放 `P2=0`，结论 `fail`）。
- 模块行数与仓外租约不变式自查：
  - `src/codist/supervisor_lease.py`：**`397` 行**（`<= 400`）
  - `src/codist/supervisor.py`：**`384` 行**（`<= 400`）
  - `tests/test_supervisor_handover.py`：**`488` 行**
  - 工作树内 `lease.json` 扫描结果：**`[]`**（零文件）
  - `~/.codist` 目录项：**`['agents.json']`**（零污染）

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |

### 2.2 全部三条注册门汇总（`run/workers/c8c92b4d64f04aa0876d6900c9bd9cef/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |
| C-02 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 0 | run/02-C-02.out | 21443e31fcc84a4ee2187594e486ac7dcfe4186c361e997d1612036413052402 |
| C-03 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_same_session_second_project_rejected | 0 | run/03-C-03.out | 90ec639917e5a1a94dbbc3b78c52cde42e86b3dd2b9b503f5c605d02602cb037 |

> 说明：
> - `dispatch/DRW-0030/T01/run/01-C-01.out` 严格未动（`722` 字节，mtime `1795812041.3394766`），原样镜像至 `run/workers/c8c92b4d64f04aa0876d6900c9bd9cef/01-C-01.out`。
> - `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，证据 `run/workers/c8c92b4d64f04aa0876d6900c9bd9cef/04-arch-check.out`（SHA-256 `79324ffb9c7e7bd6610b67774e380893408d74f7ad1525be602470975113ddbf`）。
> - `WorkerEntry` 仓内 `CODIST_HOME` 冲突实测探针：退出码 **`0`**，证据 `run/workers/c8c92b4d64f04aa0876d6900c9bd9cef/05-blocker-probe.out`（SHA-256 `67b8f58843719de8775f870d3238088898d9952ab94d2777264de8b74e4ad748`）。

---

## 3. 可执行的下一步（`propose(repair)` 申请）

申请督导开一张小修补图（或将 `tests/test_worker_entry.py` 纳入前置修补图，模式与 `DRW-0039` 一致）：

1. **最小前置修补（仅 1 个夹具文件约 5 行，零改 `test_supervisor_wake.py` / `test_supervisor_briefs.py` / `test_supervisor_budget.py`）**：
   - 在 `tests/test_worker_entry.py` 的 `WorkerEntry.setUp()` 中把工作区与 `CODIST_HOME` 分目录：`base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()`、`self.root = base / "project"`（`mkdir`）、`self.home = base / "isolated-home"`；
   - 在 `WorkerEntry.put(relative, value)` 中对以 `"isolated-home/"` 开头的路径路由写入 `self.home / relative.removeprefix("isolated-home/")`。
   - 经检 `tests/test_worker_entry.py` 仅 6 处引用 `self.home` / `isolated-home`，无任何断言要求 `self.home` 位于 `self.root` 内；此改法可一次性让 `test_supervisor_wake`、`test_supervisor_briefs`、`test_supervisor_budget` 与 `test_worker_entry` 全部使用合法仓外 `CODIST_HOME`。
2. **随后重派 `DRW-0030/T01`**：
   - 在 `src/codist/supervisor.py` 落地 `_run` 三情形无条件租约判定（带身份按现规则鉴权；无身份且存在非引导活动租约拒收落 `capability.denied`；无身份且无活动租约则引导绑定仓外 `bootstrap` 租约并在 `ops.jsonl` 留可核事实、退出时条件释放，同时兼容 `test_supervisor_loop.py` 的双实例锁与 `kill` 后重启）；
   - 在 `tests/test_supervisor_handover.py` 补齐 3 条 `_run` 用例，重跑全量回归与 baseline 评审收口。

---

## 4. 纪律核对

- 未修改任何源码、既有测试或禁写集文件（`src/codist/supervisor.py`、`src/codist/supervisor_lease.py`、`tests/test_supervisor_handover.py`、`tests/test_worker_entry.py`、`tests/test_supervisor_wake.py`、`tests/test_supervisor_queue.py`、`tests/test_supervisor_budget.py`、`tests/test_supervisor_lease_guard.py`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**` 等均零改动）。
- 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收。
