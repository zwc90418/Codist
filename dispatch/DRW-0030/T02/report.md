STATUS: done

# DRW-0030/T02 施工报告：`READY_TO_ACCEPT`（Dispatch `D-9b4d1b343eed4e02ac40b5c466f2b9bd` / Run `1472f4530df34de88aa082d70babe406`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（已新建纯域模块 `src/codist/supervisor_handover.py`，并在 `src/codist/supervisor.py` 接入显式声明全部开关的 `handover` 子命令，同步更新 `docs/capability-baseline.json` 与 `tests/test_supervisor_handover.py`，产出人工验收记录 `dispatch/DRW-0030/T02/manual-ac17-ac45.md`；全部 3 条注册门、`codist.arch check`、12 个相邻回归模块（166 例）全绿，同派发第 1 轮 `baseline` 代码评审通过：**P0 = `0`、P1 = `0`、开放 P2 = `1`（`F-01`）、P3 = `1`（`F-02`）**，结论 **`pass-with-notes`**）。
- **模块行数与不变式实测**：
  - `src/codist/supervisor_handover.py`：**`380` 行**（`domain` 层，上限 `<= 400`，零 IO/Path/argparse/墙钟，不导入 `supervisor_lease`）
  - `src/codist/supervisor.py`：**`398` 行**（`cli` 层，上限 `<= 400`，显式声明 `handover` 与 `--check`/`--to-session`/`--reason`/`--takeover`/`--capability-ref`）
  - `tests/test_supervisor_handover.py`：**`1047` 行**（覆盖 `AC-206` 全部 c1–c4、双视图兼容、AC-17/AC-45 与边界场景）
  - `docs/capability-baseline.json`：`488 → 494`（与 `enumerate_inventory()` 逐条相等，`claim_issues = []`，`unclaimed = []`，新摘要 `c8b89fb8d48e429e4a611ce1433f7a01f81eb87ff1376708a2a35e78d71ea15f`；`tests/test_capability_claim_binding.py` 与 `tests/test_code_capability_trace.py` 不在本任务 `declarations.modified` 内，保持未改供督导验收后同步棘轮常量）
  - 工作树内 `lease.json` 扫描结果：**`[]`**（零文件）

---

## 2. 注册门、架构检查与相邻回归证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Handover.test_warm_check_refuses_then_succeeds_with_legacy_view_compat | 1 | run/01-C-01.out | f50567e03ba9d5855f68d67dd25bc0e094a2c1df928df2250711219869b5d057 |

> 红证说明：`dispatch/DRW-0030/T02/run/01-C-01.out`（`952` 字节）在新建/修改任何实现文件前捕获（`AssertionError`，非 `ImportError`），原样镜像至 `run/workers/1472f4530df34de88aa082d70babe406/01-C-01.out`，落盘后未再改动，修改时间严格早于全部实现文件。

### 2.2 全部三条注册门与架构检查汇总（`run/workers/1472f4530df34de88aa082d70babe406/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_handover.Handover.test_warm_check_refuses_then_succeeds_with_legacy_view_compat | 1 | run/01-C-01.out | f50567e03ba9d5855f68d67dd25bc0e094a2c1df928df2250711219869b5d057 |
| C-02 | green | {python} -m unittest tests.test_supervisor_handover.Handover.test_warm_check_refuses_then_succeeds_with_legacy_view_compat | 0 | run/02-C-02.out | c3eb5089e09344a4671b6d302d54af56df5386a56741ae05f108c51cdc80546f |
| C-03 | green | {python} -m unittest tests.test_supervisor_handover.Handover.test_cold_takeover_requires_auth_then_succeeds | 0 | run/03-C-03.out | 9a01693f78bc734010744c75fb61c8b940aac9230c266126c29eeaa7dc4d16c0 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | `run/workers/1472f4530df34de88aa082d70babe406/04-arch-check.out` | 5d1a871782382e089da4edbc0c993c01cfb8daaf268973f702157606ae07a122 |

- **人工验收记录（X-03）**：`dispatch/DRW-0030/T02/manual-ac17-ac45.md`（记录温交接与冷接管的交接双方、交接理由、无 `loop.stopped`/`loop.started` 核对，以及新旧读取视图 `from`/`to`/`reason` 逐项相等与前任判断摘要回读）。
- **扩展回归实测**：
  - `tests.test_supervisor_handover`（全量 6 条用例，含 `Lease` 3 条 + `Handover` 3 条）：退出码 **`0`**，证据 `run/workers/1472f4530df34de88aa082d70babe406/05-handover-full.out`（SHA-256 `9a5ca846b54d9dc025583bd5c4f57b3627a60c86f29c039a5c7272cec926adeb`）。
  - 12 个相邻回归模块（`test_supervisor_handover`、`test_supervisor_lease_guard`、`test_supervisor_run_guard`、`test_supervisor_queue`、`test_supervisor_budget`、`test_supervisor_loop`、`test_supervisor_wake`、`test_supervisor_preview`、`test_supervisor_briefs`、`test_worker_entry`、`test_ledger_capability_denied`、`test_ledger_handover_event`，共 **166 条用例**）：退出码 **`0`**。

---

## 3. 受审束与 baseline 评审详情

- **受审束（已校验并绑定）**：
  - `dispatch/DRW-0030/T02/task.diff`：`94,163` 字节，SHA-256 `5dc8f716dad1f24dd47361d068f7400400c26d649bb73a339c987527d1305113`
  - `dispatch/DRW-0030/T02/code-bundle.json`：`3,828` 字节，SHA-256 `18993710274d315285db27261ef78dc343d85c8068d1262e9d3893468ce4984a`（`at = 2026-11-28T07:51:22+08:00`；`changed = declared = ["docs/capability-baseline.json", "src/codist/supervisor.py", "src/codist/supervisor_handover.py", "tests/test_supervisor_handover.py"]`，`undeclared = []`）
- **评审运行与产出**：
  - 命令：`python -X utf8 -m codist.review run --root . --type code --task DRW-0030/T02 --dispatch-id D-9b4d1b343eed4e02ac40b5c466f2b9bd --self-review-round 1 --at 2026-11-28T07:51:22+08:00 --report reviews/D-9b4d1b343eed4e02ac40b5c466f2b9bd.json --json`
  - 评审记录路径：**`reviews/D-9b4d1b343eed4e02ac40b5c466f2b9bd.json`**
  - 透镜原答：`dispatch/DRW-0030/T02/review-runs/D-9b4d1b343eed4e02ac40b5c466f2b9bd/1/lens-answer.json`（`5,933` 字节，SHA-256 `195b580569e2558839337312b2d18879cd28309948d8b66c09cb402aa0b630fa`）
  - 运行与复核日志：`run/workers/1472f4530df34de88aa082d70babe406/07-review-run-1.out`（退出码 `0`）、`run/workers/1472f4530df34de88aa082d70babe406/08-review-check.out`（退出码 `0`，`records=ok`）
  - 通道：`priority=1 codex/custom/gpt-6.2-astra`（`effort=high`，探针 `ok=true` `latency_ms=14282`）
  - `mode`：**`baseline`**
  - 计数与结论：**P0 = `0`，P1 = `0`，开放 P2 = `1`（`F-01`），开放 P3 = `1`（`F-02`）**，结论 **`pass-with-notes`**（三透镜 `arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`）。

---

## 4. 开放 P2 清单与纪律核对

- **开放 P2 逐条清单（交接记债）**：
  - **`F-01`**（`P2` / `biz` / `BIZ_NOT_IMPLEMENTED` / `src/codist/supervisor.py:300`）：无现有租约时的冷接管分支先调用 `guard.rotate(...)` 再接 `assert existing is not None`（注：实际 `supervisor_lease.LeaseStore.rotate` 在 `require_existing=True` 且无租约时必抛 `LeaseError(E_SCOPE_DRIFT)` 并记 `capability.denied`，不会落盘也不会走到 `assert`，但控制流可改写为显式拒绝以消除可读性歧义；按 P2 记债交由后续窗口收口）。
- **纪律核对**：
  - 仅创建/修改任务声明集合内文件（`src/codist/supervisor_handover.py`、`src/codist/supervisor.py`、`tests/test_supervisor_handover.py`、`docs/capability-baseline.json`）及任务证据产物（`dispatch/DRW-0030/T02/*`、`run/workers/1472f4530df34de88aa082d70babe406/*`）；`reviews/D-9b4d1b343eed4e02ac40b5c466f2b9bd.json` 仅由 `codist.review run` 发布。
  - 未修改任何禁写集文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`、`supervisor_queue.py`、`supervisor_wake.py`、`supervisor_loop.py`、`ledger_core.py`、`ledger_shapes.py` 等均零改动）。
  - 未执行任何 Git 写操作；未启用宿主 Goal / 自循环；未宣布验收，交由督导核验收口。
