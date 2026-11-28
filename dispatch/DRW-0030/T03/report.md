STATUS: done

# DRW-0030/T03 施工报告：`READY_TO_ACCEPT`（Dispatch `D-21dc641190384708a2228c68630076c2` / Run `5652cb1fdcb04adda5f7eae1d00bee27`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（已新建 `service` 层模块 `src/codist/supervisor_adhoc.py` 与离线测试 `tests/test_supervisor_adhoc.py`，在 `src/codist/supervisor.py` 接入显式声明全部参数的 `pause` 与 `adhoc` 子命令，并同步更新 `docs/capability-baseline.json`；全部 4 条注册门、`codist.arch check`（`findings=[]`）与 13 个相邻回归模块（169 例）全绿，同派发第 1 轮 `baseline` 代码评审通过：**P0 = `0`、P1 = `0`、开放 P2 = `1`（`F-01`）、P3 = `0`**，结论 **`pass-with-notes`**）。
- **模块行数与不变式实测**：
  - `src/codist/supervisor_adhoc.py`：**`344` 行**（`service` 层，上限 `<= 400`，无 CLI 导入、无 `argparse`）
  - `src/codist/supervisor.py`：**`399` 行**（`cli` 层，上限 `<= 400`，显式逐个声明 `pause` / `adhoc` / `run` / `confirm` 及其全部开关，无循环折叠）
  - `tests/test_supervisor_adhoc.py`：**`644` 行**（覆盖 `AC-207/c1`、`c2`、`c4` 与 `W-05` 负例与边界）
  - `docs/capability-baseline.json`：`494 → 506`（与 `enumerate_inventory()` 逐条相等，`claim_issues = []`，`unclaimed = []`，新摘要 `d93f9af9812df351ad3b4a5bd451ab6daf2d2478344a9a533f36f8ce78ad0507`；`tests/test_capability_claim_binding.py` 与 `tests/test_code_capability_trace.py` 不在本任务声明写集内，保持未改供督导验收后同步棘轮常量）

---

## 2. 注册门、架构检查与相邻回归证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_reuses_best_channel_and_events | 1 | run/01-C-01.out | cc1adcd231ef4f1d5b0fc6c6974ff9ea8e8efe7d7b3f5232d1a5654d389f3c27 |

> 红证说明：`dispatch/DRW-0030/T03/run/01-C-01.out`（`972` 字节）在新建/修改任何实现文件前捕获（`AssertionError`，非 `ImportError`），原样镜像至 `run/workers/5652cb1fdcb04adda5f7eae1d00bee27/01-C-01.out`，落盘后未再改动，修改时间严格早于全部实现文件。

### 2.2 全部四条注册门与架构检查汇总（`run/workers/5652cb1fdcb04adda5f7eae1d00bee27/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_reuses_best_channel_and_events | 1 | run/01-C-01.out | cc1adcd231ef4f1d5b0fc6c6974ff9ea8e8efe7d7b3f5232d1a5654d389f3c27 |
| C-02 | green | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_reuses_best_channel_and_events | 0 | run/02-C-02.out | d21565d8849636c052a12e37a37396f0db521ed64c991ef0fd0a422384e832ad |
| C-03 | green | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_readonly_concurrent | 0 | run/03-C-03.out | fec2dc2162d9118c723a65382f66d5d541b2cf710000423551aa9e82f7b58d74 |
| C-04 | green | {python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_drained_without_write_authority_rejected | 0 | run/04-C-04.out | 53c2609a8fb255e986768465c4717e057a231e51213b3bbed328a244084b94e8 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | `run/workers/5652cb1fdcb04adda5f7eae1d00bee27/05-arch-check.out` | 76c233057f7a34c7a4c8ac2324d7a0ce471184c5fd958f8aa8da2a547e03cf3a |

- **架构检查结果**：`findings = []`（`0` 阻断；`W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED` 属施工期预期告警）。
- **相邻回归实测**：
  - 13 个相邻回归模块（`test_supervisor_adhoc`、`test_supervisor_handover`、`test_supervisor_lease_guard`、`test_supervisor_run_guard`、`test_supervisor_queue`、`test_supervisor_budget`、`test_supervisor_loop`、`test_supervisor_wake`、`test_supervisor_preview`、`test_supervisor_briefs`、`test_worker_entry`、`test_ledger_capability_denied`、`test_ledger_handover_event`，共 **169 条用例**）：退出码 **`0`**，证据 `run/workers/5652cb1fdcb04adda5f7eae1d00bee27/06-adjacent-regression.out`（SHA-256 `120f19f21c7b2d1b2c6f762f179ef007036dc6c2fb65bbc77a640b3066e30853`）。

---

## 3. 受审束与 baseline 评审详情

- **受审束（已校验并绑定）**：
  - `dispatch/DRW-0030/T03/task.diff`：`85,481` 字节，SHA-256 `a647ce8ecd3111c61ad6588c070ba53f50f146df73400b395b951b0bdf6d9813`
  - `dispatch/DRW-0030/T03/code-bundle.json`：`4,354` 字节，SHA-256 `a77232f2ce3b03977675981e3aa817228e717ffe73a459c28d6cd053c856213d`（`at = 2026-11-28T08:16:29+08:00`；`changed = declared = ["docs/capability-baseline.json", "src/codist/supervisor.py", "src/codist/supervisor_adhoc.py", "tests/test_supervisor_adhoc.py"]`，`undeclared = []`）
- **评审运行与产出**：
  - 命令：`python -X utf8 -m codist.review run --root . --type code --task DRW-0030/T03 --dispatch-id D-21dc641190384708a2228c68630076c2 --self-review-round 1 --at 2026-11-28T08:16:29+08:00 --report reviews/D-21dc641190384708a2228c68630076c2.json --json`
  - 评审记录路径：**`reviews/D-21dc641190384708a2228c68630076c2.json`**
  - 透镜原答：`dispatch/DRW-0030/T03/review-runs/D-21dc641190384708a2228c68630076c2/1/lens-answer.json`（`4,536` 字节，SHA-256 `8610ee8261f1b3a93ce8d545294425043fe14838b520cc2372cd2d5bd711f299`）
  - 运行与复核日志：`run/workers/5652cb1fdcb04adda5f7eae1d00bee27/07-review-run-1.out`（退出码 `0`）、`run/workers/5652cb1fdcb04adda5f7eae1d00bee27/08-review-check.out`（退出码 `0`，`records=ok`）
  - 通道：`priority=1 codex/custom/gpt-6.2-astra`（`effort=high`，探针 `ok=true` `latency_ms=12719`）
  - `mode`：**`baseline`**
  - 计数与结论：**P0 = `0`，P1 = `0`，开放 P2 = `1`（`F-01`），开放 P3 = `0`**，结论 **`pass-with-notes`**（三透镜 `arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`）。

---

## 4. 开放 P2 清单与纪律核对

- **开放 P2 逐条清单（交督导落账，下游 T04 收口）**：
  - **`F-01`**（`P2` / `biz` / `BIZ_WIRING_MISSING` / `src/codist/supervisor_adhoc.py:251`）：`pause --drain/--interrupt` 当前只持久化 `run/supervisor/adhoc_state.json`，尚未接入 `supervisor_wake` / 主循环 `on_tick` 的主派工暂停、排空冻结与中断回收路径（注：`supervisor_wake.py` 与 `supervisor_loop.py` 在本图禁写集内，`AdhocDrainCoordinator` 与 `supervisor.py` 的 `on_tick` 冻结守卫及单次确认恢复接线按图纸定义归下游 `DRW-0030/T04` 收口）。
- **纪律核对**：
  - 仅创建/修改任务声明集合内文件（`src/codist/supervisor_adhoc.py`、`src/codist/supervisor.py`、`tests/test_supervisor_adhoc.py`、`docs/capability-baseline.json`）及任务证据产物（`dispatch/DRW-0030/T03/*`、`run/workers/5652cb1fdcb04adda5f7eae1d00bee27/*`）；`reviews/D-21dc641190384708a2228c68630076c2.json` 仅由 `codist.review run` 发布。
  - 未修改任何禁写集文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`、`supervisor_queue.py`、`supervisor_wake.py`、`supervisor_loop.py`、`supervisor_lease.py`、`ledger_core.py`、`ledger_shapes.py` 等均零改动）。
  - 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收，交由督导核验收口。
