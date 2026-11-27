STATUS: done

# DRW-0030/T01 施工报告（第 4 轮）：`READY_TO_ACCEPT`（Dispatch `D-f143bec6946b44f2a1267fc05ee1ca27` / Run `8751fe0c04f74041a92ff413fdbfcf9c`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（独立修补图 `DRW-0040` 已收口 `_run` 守卫无条件判定与夹具仓外隔离；本轮零改源码与夹具，复跑全部三条注册门、`codist.arch check` 及 14 个相邻回归模块全绿，并完成同派发第 1 轮 `baseline` 代码评审与校验，**P0 = `0`、P1 = `0`、开放 P2 = `0`**）。
- **模块行数与不变式实测**：
  - `src/codist/supervisor_lease.py`：**`397` 行**（上限 `<= 400`）
  - `src/codist/supervisor.py`：**`399` 行**（上限 `<= 400`）
  - `tests/test_supervisor_handover.py`：**`488` 行**
  - 工作树内 `lease.json` 扫描结果：**`[]`**（零文件）

---

## 2. 注册门、架构检查与相邻回归证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |

> 红证说明：沿用既有 `dispatch/DRW-0030/T01/run/01-C-01.out`（`722` 字节，`mtime=1795812041.3394766`，字节与修改时间均未动），原样镜像至 `run/workers/8751fe0c04f74041a92ff413fdbfcf9c/01-C-01.out`。

### 2.2 全部三条注册门与架构检查汇总（`run/workers/8751fe0c04f74041a92ff413fdbfcf9c/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 1 | run/01-C-01.out | 202e716c27f336e4bcb6cb3ab5d103ce79b035111dce6cb47e9a0e92c5cab373 |
| C-02 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch | 0 | run/02-C-02.out | 51ce244ce4aad19cd9f1f7d772c603a5712e1543f5f411dab341c2150d0d25ba |
| C-03 | green | {python} -m unittest tests.test_supervisor_handover.Lease.test_same_session_second_project_rejected | 0 | run/03-C-03.out | 0581cd6aa3426f7ffb135cc559107df661e46a01c3204f9893b16aed8f964a94 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | `run/workers/8751fe0c04f74041a92ff413fdbfcf9c/04-arch-check.out` | 79324ffb9c7e7bd6610b67774e380893408d74f7ad1525be602470975113ddbf |

- **扩展回归实测**：
  - `tests.test_supervisor_handover`（全量 3 条用例）：退出码 **`0`**，证据 `run/workers/8751fe0c04f74041a92ff413fdbfcf9c/05-handover-full.out`（SHA-256 `4d9e045ab435813374b4433bfcfebdf0ac2a6bf42e1df97ffd55a472651bc3a2`）。
  - 14 个相邻回归模块（`test_supervisor_handover`、`test_supervisor_lease_guard`、`test_supervisor_run_guard`、`test_supervisor_queue`、`test_supervisor_budget`、`test_supervisor_loop`、`test_supervisor_wake`、`test_supervisor_preview`、`test_supervisor_briefs`、`test_worker_entry`、`test_ledger_capability_denied`、`test_ledger_handover_event`、`test_capability_claim_binding`、`test_code_capability_trace`，共 **185 条用例**）：退出码 **`0`**，证据 `run/workers/8751fe0c04f74041a92ff413fdbfcf9c/06-adjacent-regression.out`（SHA-256 `6c46288de8222921d9f4f2b0bd0772d380fa29ec042b3eb6d1dedf360be3de4d`）。

---

## 3. 受审束与 baseline 评审详情

- **受审束（已校验并绑定）**：
  - `dispatch/DRW-0030/T01/task.diff`：`87,621` 字节，SHA-256 `707c4df8e52343b6ead49ac60631bd47fa56f4ac583a9cc0daa845aae17e4d96`
  - `dispatch/DRW-0030/T01/code-bundle.json`：`4,089` 字节，SHA-256 `1885647bfe7b9b1888b7bcc8ffe737d5a6e13a5ff4ce7608d504277f1fe9f21a`（`at = 2026-11-28T07:29:27+08:00`；`changed = ["src/codist/supervisor.py", "src/codist/supervisor_lease.py", "tests/test_supervisor_handover.py"]`，`declared = ["docs/capability-baseline.json", "src/codist/supervisor.py", "src/codist/supervisor_lease.py", "tests/test_supervisor_handover.py"]`，`undeclared = []`）
- **评审运行与产出**：
  - 命令：`python -X utf8 -m codist.review run --root . --type code --task DRW-0030/T01 --dispatch-id D-f143bec6946b44f2a1267fc05ee1ca27 --self-review-round 1 --at 2026-11-28T07:29:27+08:00 --report reviews/D-f143bec6946b44f2a1267fc05ee1ca27.json --json`
  - 评审记录路径：**`reviews/D-f143bec6946b44f2a1267fc05ee1ca27.json`**（`6,075` 字节，SHA-256 `8ecbb56757b7914c12374ffee01a60c31df5d6509c8e769dc5fad48cfa474f2c`）
  - 透镜原答：`dispatch/DRW-0030/T01/review-runs/D-f143bec6946b44f2a1267fc05ee1ca27/1/lens-answer.json`（`3,273` 字节，SHA-256 `12d057db3f13034fe448e675b0ef3485a8a9c9edf95f8efdec9adfc38e2f164b`）
  - 运行与复核日志：`run/workers/8751fe0c04f74041a92ff413fdbfcf9c/07-review-run-1.out`（退出码 `0`）、`run/workers/8751fe0c04f74041a92ff413fdbfcf9c/08-review-check.out`（退出码 `0`，`records=ok`）
  - 通道：`priority=1 codex/custom/gpt-6.2-astra`（`effort=high`，探针 `ok=true` `latency_ms=8266`）
  - `mode`：**`baseline`**
  - 计数与结论：**P0 = `0`，P1 = `0`，开放 P2 = `0`**，结论 **`pass-with-notes`**（三透镜 `arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`）。

---

## 4. 开放 P2 清单与纪律核对

- **开放 P2 逐条清单**：**无**（`findings = []`，开放 P2 = `0`）。
- **纪律核对**：
  - 未修改 `src/codist/supervisor.py`、`src/codist/supervisor_lease.py`、`tests/test_supervisor_handover.py`、`tests/test_worker_entry.py`、`tests/test_supervisor_loop.py`、`tests/test_supervisor_run_guard.py` 及任何禁写集文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`、`supervisor_queue.py`、`supervisor_wake.py`、`supervisor_loop.py`、`ledger_core.py`、`ledger_shapes.py`、`channel_adapter.py` 等均零改动；`reviews/D-f143bec6946b44f2a1267fc05ee1ca27.json` 仅由 `codist.review run` 发布）。
  - `dispatch/DRW-0030/T01/run/01-C-01.out` 字节与修改时间原样保持未动；工作树内零 `lease.json`。
  - 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收，交由督导核验收口。
