STATUS: done

# DRW-0040/T01 施工报告：`READY_TO_ACCEPT`（Dispatch `D-e91f9b206af04d8db87707d8897450fe` / Run `090b6d3b785a49b78a561cd7f5440bb0`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（`_run` 租约守卫已改为无条件判定、三处夹具与回归对齐完成、10 条注册门与 `codist.arch check` 及相邻回归全绿、同派发第 1 轮 baseline 评审已落盘且 **P0=0 / P1=0 / 开放 P2=0**）。
- **核心核验数据**：
  - `src/codist/supervisor.py` 实测行数：**`399` 行**（上限 `<= 400`）。
  - `src/codist/supervisor_lease.py` 实测行数：**`397` 行**（上限 `<= 400`，本轮零改动）。
  - 工作树内 `lease.json` 扫描结果：**`[]`**（零文件）；`~/.codist/runtime` 仅含正在运行的常驻督导自身租约目录 `['.lease.lock', 'codist-64bc8b2594fe6949']`，测试零污染。

---

## 2. `_run` 守卫三条判定路径、引导事实与退出处理

### 2.1 三条判定路径（`src/codist/supervisor.py`：`SupervisorLeaseGuard.run_lease` + `SupervisorCli._run`）

1. **带身份调用（`caller_from_env() is not None`）**：
   - 无条件走 `self.authorize("run", caller, now=at)` 按既有规则核验角色、session、epoch 与 `lease_key`；不通过则抛 `LeaseError`（`E_SCOPE_DRIFT` / `E_FIELD_OUT_OF_RANGE`），由 `SupervisorLeaseGuard._run_guarded` 经既有 `record_capability_denied` 落 `capability.denied`，CLI 退出 `2`（系统故障退出 `3`），零派发事实落账。
   - 不论是否已有租约，带身份路径绝不回落至引导路径。
2. **不带身份且已有活动租约（`caller is None` 且 `self.store.read() is not None`）**：
   - `self.store.read()` 强制执行 `_assert_outside_repo()`（`CODIST_HOME` 落入工作树时直接报 `E_FIELD_OUT_OF_RANGE`，无任何跳过旁路）及符号链接/损坏 JSON 拒绝。
   - **非引导会话租约（无论 PID 生死）或存活/状态未知的引导租约**：一律走 `self.authorize("run", None, now=at)` 拒绝（`E_SCOPE_DRIFT` + 账本 `capability.denied`，退出 `2`，零派发事实、不触碰 `run/supervisor/`）。
   - **仅当现有租约为 `bootstrap:*` 且 `supervisor_loop._default_is_pid_alive(cur.supervisor_pid) == "dead"`（前实例被强杀残留）**：通过既有原子 CAS `self.rotate(..., expected_epoch=cur.epoch, supervisor_pid=os.getpid(), current_lease_key=cur.lease_key, now=at)` 恢复接管（并发竞争者因 epoch 失配被拒并落 `capability.denied`）。
3. **不带身份且无活动租约（`caller is None` 且 `self.store.read() is None`）**：
   - 通过既有 `self.bind(f"bootstrap:{os.getpid()}:{secrets.token_hex(4)}", supervisor_pid=os.getpid(), now=at)` 在仓外 `$CODIST_HOME/runtime/<project_id>/lease.json` 原子绑定新租约放行（并发启动双实例竞争时败者被拒并落 `capability.denied`）。

### 2.2 引导时落的可核事实与退出时的租约处理

- **引导事实（不新造账本事件类型，复用既有租约 API 与 `ops.jsonl`）**：
  1. 仓外 `$CODIST_HOME/runtime/<project_id>/lease.json` 经 `SupervisorLeaseGuard.bind` / `rotate` 原子落盘（含 `session_id=bootstrap:<pid>:<hex>`、`supervisor_pid`、`epoch`、`project_id`、`updated_at`）。
  2. 在 `SupervisorLoop` `on_startup` 回调中经既有 `loop.ops_log.append` 写入 `supervisor.lease.bootstrapped`（含 `epoch`、`project_id`、`recovered`、`session_id`、`supervisor_pid`，**绝不写 `lease_key`**，且不触碰空闲项目 `ledger/`）。
- **退出时租约处理**：
  - **带身份调用（外部托管租约）**：退出时**原样保留**外部 `lease.json`，不做任何修改或删除。
  - **引导路径（`boot=True`）**：在 `run_lease` 的 `finally` 块中，于 `_runtime_locked()` + `_pin_path(..., create=False)` 保护下重读 `lease.json`，**仅当 `(session_id, epoch)` 与 `hmac.compare_digest(cur.lease_key, lease.lease_key)` 均严格匹配当前引导租约时**才通过 `_unlink_pinned` 释放，绝不误删期间被轮换/接管的新租约；若进程遭硬杀（`kill`/`SIGKILL`），则由下次启动经死 PID `bootstrap:*` 原子 `rotate` 路径接管。

### 2.3 夹具与测试改动（写集内，既有断言零删减）

- `tests/test_worker_entry.py`：`WorkerEntry.setUp()` 将项目根 `self.root = base / "project"` 与 `self.home = base / "isolated-home"` 分目录置于仓外临时目录并弹出继承的 `CODIST_SUPERVISOR_*`；`WorkerEntry.put()` 将 `isolated-home/*` 路由写入 `self.home`；所有断言零改动。
- `tests/test_supervisor_loop.py`：`SingleInstance.test_second_instance_rejected` 保留全部拒绝断言（非 0 退出、`out2==""`、在途文件零改动、`proc1` 存活），仅按新守卫实际返回码将第 130 行错误码从 `E_SUPERVISOR_ALREADY_RUNNING` 对齐为 `E_SCOPE_DRIFT`；在 `_subprocess_env`、`LoopAndLogs.setUp`、`Reconcile.setUp` 中清除继承的 `CODIST_SUPERVISOR_*`。
- `tests/test_supervisor_run_guard.py`（新建）：覆盖他人活动租约/死 PID 外部会话租约被拒且零派发事实、`CODIST_HOME` 落入工作树被拒无旁路（`E_FIELD_OUT_OF_RANGE`）、无租约引导落事实与退出释放、死 PID 引导租约原子恢复、带有效身份放行并保留外部租约、worker 身份被拒。

---

## 3. 注册门与实测证据

### 3.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_run_guard | 1 | run/01-C-01.out | 1f21132f6c2767ae7d7cbcd89ae6c66f48251c0a6fdf1588ee6bcbb95a2fd71b |

> 红证说明：在修改 `src/codist/supervisor.py` 之前实跑捕获（`dispatch/DRW-0040/T01/run/01-C-01.out`，`mtime_ns=1795821234181464600` 早于 `src/codist/supervisor.py` `mtime_ns=1795821281319421700`），`RunGuard.test_foreign_live_lease_refused` 以 `AssertionError: 0 != 2` 失败，事后零覆盖并原样镜像至 `run/workers/090b6d3b785a49b78a561cd7f5440bb0/01-C-01.out`。

### 3.2 全部十条注册门、架构检查与相邻回归汇总（`run/workers/090b6d3b785a49b78a561cd7f5440bb0/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_run_guard | 1 | run/01-C-01.out | 1f21132f6c2767ae7d7cbcd89ae6c66f48251c0a6fdf1588ee6bcbb95a2fd71b |
| C-02 | green | {python} -m unittest tests.test_supervisor_run_guard | 0 | run/02-C-02.out | 29df5f2ad56f0084244f5b5495bc2dea86e9a4fc5bb25f99ec6a68b0cb340406 |
| C-03 | green | {python} -m unittest tests.test_supervisor_wake | 0 | run/03-C-03.out | f6111b4cd57eef9e6b043918cd157d1ce149ae66da559af1e5f768cd8e72ef21 |
| C-04 | green | {python} -m unittest tests.test_supervisor_briefs | 0 | run/04-C-04.out | 75a56df2a6a68e5a2020c9dc8d72a1661fece570f0326d389f4e1c0ca4b191a9 |
| C-05 | green | {python} -m unittest tests.test_supervisor_loop | 0 | run/05-C-05.out | 0a358bda37c332516e029d709c61b65008b94895cdd8dd3d237e343fce34e09d |
| C-06 | green | {python} -m unittest tests.test_supervisor_queue.QueueOrder.test_three_drawings_in_order | 0 | run/06-C-06.out | 8afac50c31a7c21fbc4bbf1e92afe83c5bb88920f04716e13949ecbfdffb5be3 |
| C-07 | green | {python} -m unittest tests.test_supervisor_queue.QueueOrder.test_dependency_inversion_rejected | 0 | run/07-C-07.out | 9732a3ff5368b02b211c4f5f61775c833916e1bcc9c4cc6c53852a29957dcec5 |
| C-08 | green | {python} -m unittest tests.test_supervisor_queue.RepairStack.test_pop_back_to_main | 0 | run/08-C-08.out | b9f1bea7c936e93c8f5cc4fda96993e6dc0dc1f06665183234360c2acb028ae5 |
| C-09 | green | {python} -m unittest tests.test_supervisor_queue.Delegation.test_stage_delegation_advances_and_missing_blocks_confirm | 0 | run/09-C-09.out | 6ba17f29cbcf87012b90adb4f2f02a741e869fac8301920a96e85d49732b5b3c |
| C-10 | green | {python} -m unittest tests.test_supervisor_queue.QueueExhausted.test_milestone_coverage_gates_stage_close | 0 | run/10-C-10.out | bc021b86b4751d82723b0c309cc33907d0ef100cb2d7c62c9fd9385d49092194 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | `run/workers/090b6d3b785a49b78a561cd7f5440bb0/11-arch-check.out` | 79324ffb9c7e7bd6610b67774e380893408d74f7ad1525be602470975113ddbf |

- **相邻全量回归退出码（均在继承 `CODIST_LIVE_PROBE=1` 下实测）**：
  - `tests.test_worker_entry`：退出码 **`0`**（`8.17s`）
  - `tests.test_supervisor_handover`：退出码 **`0`**（`1.92s`）
  - `tests.test_supervisor_lease_guard`：退出码 **`0`**（`0.88s`）
  - `tests.test_supervisor_queue`（全量）：退出码 **`0`**（`3.55s`）
  - `tests.test_supervisor_budget`（全量）：退出码 **`0`**（`23.83s`）
  - `tests.test_next_preflight`：退出码 **`0`**（`1.91s`）
  - `tests.test_delegation_anchor`：退出码 **`0`**（`0.91s`）

---

## 4. 受审束与 baseline 评审详情

- **受审束（已校验并绑定）**：
  - `dispatch/DRW-0040/T01/task.diff`：`20,669` 字节，SHA-256 `709452c85b55ef58a4303b07a4a311821f652a32a1f2095012e19fbc084fa7bc`
  - `dispatch/DRW-0040/T01/code-bundle.json`：`3,703` 字节，SHA-256 `dd04b023452b7a5fbe36a5373bc50f6bfc2ffc946de57b6a94e067229c2165c1`（`at = 2026-11-28T07:18:06+08:00`；`changed = declared = ["src/codist/supervisor.py", "tests/test_supervisor_loop.py", "tests/test_supervisor_run_guard.py", "tests/test_worker_entry.py"]`，`undeclared = []`）
- **评审运行与产出**：
  - 命令：`python -X utf8 -m codist.review run --root . --type code --task DRW-0040/T01 --dispatch-id D-e91f9b206af04d8db87707d8897450fe --self-review-round 1 --at 2026-11-28T07:18:06+08:00 --report reviews/D-e91f9b206af04d8db87707d8897450fe.json --json`
  - 评审记录路径：`reviews/D-e91f9b206af04d8db87707d8897450fe.json`（`5,359` 字节，SHA-256 `faf58230cb617adf065e6ec3ce6c6ab5603c55d78ef2d5e2f6216672a3c98193`）
  - 透镜原答：`dispatch/DRW-0040/T01/review-runs/D-e91f9b206af04d8db87707d8897450fe/1/lens-answer.json`（`2,483` 字节，SHA-256 `f991bc6a91b87b19b752e012a17c0f568ab441be54a4210982182a3265705fa8`）
  - 运行与复核日志：`run/workers/090b6d3b785a49b78a561cd7f5440bb0/12-review-run-1.out`（退出码 `0`）、`13-review-check.out`（退出码 `0`，`records=ok`）
  - 通道：`priority=1 codex/custom/gpt-6.2-astra`（`effort=high`，探针 `ok=true` `latency_ms=13047`）
  - `mode`：**`baseline`**
  - 计数与结论：**P0 = `0`，P1 = `0`，开放 P2 = `0`**，结论 **`pass-with-notes`**（三透镜 `arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`）。

---

## 5. 开放 P2 清单与纪律核对

- **开放 P2 清单**：**无**（`findings = []`，开放 P2 = `0`）。
- **禁写集与纪律核对**：
  - 仅改动写集内 4 个文件（`src/codist/supervisor.py`、`tests/test_worker_entry.py`、`tests/test_supervisor_loop.py`、`tests/test_supervisor_run_guard.py`）；未触碰 `supervisor_lease.py`、`supervisor_wake.py`、`supervisor_queue.py`、`channel_adapter.py`、`test_supervisor_handover.py`、`.codist/agents.json`、`prd/`、`arch/`、`drawings/`、`ledger/`、`run/supervisor/`、`dispatch/**/dry-run.md` 及既有评审记录（`reviews/D-e91f9b206af04d8db87707d8897450fe.json` 仅由 `codist.review run` 发布）。
  - 工作树内零 `lease.json`；未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收，交由督导核验收口。
