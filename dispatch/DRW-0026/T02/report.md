STATUS: blocked
PROPOSE: repair

# DRW-0026 T02 阻塞报告：需要 ARCH 修订（`ledger_query.py` 与 `ledger_view.py` 均撞 400 行硬上限）

## 结论（卡点与规则）

- **卡在哪个对象的哪条规则**：`src/codist/ledger_query.py` 撞 `ARCH-0001` 400 行文件上限（`E_ARCH_RATCHET_NEW /ratchet/src/codist/ledger_query.py: src/codist/ledger_query.py 超过 400 行且不在基线`，实测记录见 `dispatch/DRW-0026/T02/run/arch-check-over400.out`）。
- **为何「先腾再增」与拆分到 `ledger_view.py` 均放不下**：
  - 本轮按派工要求完成「先腾再增」与完整 L4 实现验证（红测 `C-01`、绿测 `C-02`、W-03 负例 `C-03` 及全部 7 类欠账与损坏债务表 fail-closed 均离线跑通）：
    - 将 `src/codist/ledger_query.py` 内既有 L3 逻辑深度收紧后仍需 **310 行**（260 非空行：共享已验证事件加载、四项过滤校验含 22 条 W-01 负例、12 类事件任务坐标归属、紧凑摘要与收据路径引用、`LedgerQuery`）；
    - L4 只读收口清债台账（`stage=close` 确定性推导 + 7 类欠账聚合：P2 评审债、带期 P3、ARCH 双锚三表、`REVIEW-DEBT`、`RUN-DEBT`、教学债、未恢复 `deferred` + 全部损坏表 fail-closed）紧凑实现需 **228 行**（206 非空行）；
    - 合并实测 **`src/codist/ledger_query.py` = 542 行（477 非空行）**，超出 400 行硬上限 **+142 行**（即使删光全部空行与 docstring 仍超 400）。
  - `src/codist/ledger_view.py` 现为 **384/400 行**（接入 `TIERS=(1,2,3,4)`、`tier == 4` 薄转发与 `CloseDebtProjection` 后即达 **393/400 行**，仅余 7 行，且 DRW-0026 明确禁止把 L4 七源计算塞入 `ledger_view.py`）。
  - `src/codist/ledger.py` 为 `cli` 层（143/400 行），ARCH-0001 禁止边 `service -> cli` 导致 `ledger_view`/`ledger_query` 不得把 L4 计算下放至 `ledger.py`。
  - 写集与禁写集禁止自创未在 `ARCH-0001` 登记的新模块文件（否则触发 `E_ARCH_MODULE_UNMAPPED`）。
- **处置**：遵照派工明确指示（「两处都放不下时，在 `report.md` 里写成『需要 ARCH 修订』并停手，不要超 400」）与 `AGENTS.md` 硬规矩 2，已将本轮修改的 4 个文件（`ledger_query.py`、`ledger_view.py`、`ledger.py`、`test_ledger_query.py`）恢复回 `HEAD` 基线，保持全部文件 `≤ 400` 行、`codist.arch check` 绿灯与现有 30 条测试全绿，停手上报等待 ARCH 修订。

## ① 逐条 `steps[]` 实测结果（恢复基线前离线原型实跑证据）

| `run.id` | Step | 命令 | 期望退出码 | 实测退出码 | 证据文件 | 备注 |
|---|---|---|---|---|---|---|
| `C-01` | 1 (red) | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` | 1 | `1`（`AssertionError: 3 != 0 : E_FIELD_OUT_OF_RANGE: --tier must be one of {1,2,3}`） | `dispatch/DRW-0026/T02/run/01-red.out` | 真红测（非 `ImportError`） |
| `C-02` | 2 (green) | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` | 0 | `0`（`Ran 1 test in 1.592s OK`） | `dispatch/DRW-0026/T02/run/02-c02.out` | 原型全绿，但因超 400 行已回退 |
| `C-03` | 3 (W-03) | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_tier4_rejected_outside_close_stage` | 0 | `0`（`Ran 1 test in 3.792s OK`） | `dispatch/DRW-0026/T02/run/03-c03.out` | 原型全绿（含 7 类损坏表 fail-closed），已回退 |
| ARCH | 阻断核验 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0 | 非 0（`E_ARCH_RATCHET_NEW`） | `dispatch/DRW-0026/T02/run/arch-check-over400.out` | 触发 400 行硬红线，停手回退 |

## ② 函数级行数拆分实测（原型态 vs 恢复后基线态）

| 文件 | 恢复后实测行数（当前工作区） | 原型态实测行数 | 上限 | 结论 |
|---|---:|---:|---:|---|
| `src/codist/ledger_query.py` | **392** | **542**（477 非空：L3 310 行 + L4 228 行） | ≤400 | 恢复至基线；单文件放不下 L3+L4 |
| `src/codist/ledger_view.py` | **384** | **393**（仅加 `TIERS`/转发/`CloseDebtProjection`） | ≤400 | 恢复至基线；无空间承接 L4 七源聚合 |
| `src/codist/ledger.py` | **143** | **143** | ≤400 | `cli` 层；不可承载 `service` 投影逻辑 |
| `tests/test_ledger_query.py` | **575** | **964** | 测试文件 | 恢复至基线 |

原型态 `ledger_query.py` 逐段统计：
- L3 + 共享只读加载（行 1–298、531–542）：**310 行**（`load_verified_events` 16、过滤解析 56、`_resolve_event_tasks` 58、摘要/路径/`project_l3` 55、`LedgerQuery` 12 等）。
- L4 收口清债（行 301–528）：**228 行**（`_derive_close_milestone` 61、`_arch_due_row` 15、`_collect_p2_p3` 16、`_collect_arch_and_run_debt` 37、`_collect_review_and_teaching_debt` 35、`_collect_unresumed_deferred` 29、`build_tier4` 23）。

## ③ 恢复基线后的工作区健康验收

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md`：**exit=0**（仅既有 `W_ARCH_BUDGET_UNCALIBRATED`）。
- `py -X utf8 -m unittest tests.test_ledger_query tests.test_ledger_view`：**Ran 30 tests in 15.629s OK**（零回归）。
- 能力基线核对：`enumerate_inventory()` **486** == `docs/capability-baseline.json` `ratchet.total` **486** == `items` **486**（未改动基线文件）。
- 仅恢复本任务触碰的 4 个文件，未触碰共享工作区内其他并行任务改动（`DRW-0030` 等），未写 Git，未触碰禁写集。

## ④ `git status --porcelain`（本任务写集范围）

```text
?? dispatch/DRW-0026/T02/report.md
?? dispatch/DRW-0026/T02/run/
```

注：`src/codist/ledger_query.py`、`src/codist/ledger_view.py`、`src/codist/ledger.py`、`tests/test_ledger_query.py`、`docs/capability-baseline.json` 均无残留改动（0 diff）。

## ⑤ 自评审计数

- **未执行自评审（N/A）**：因命中 ARCH 400 行硬红线并按派工要求停手上报「需要 ARCH 修订」，未提交超限生产代码，故未触发 `scripts/review.py`（`P0=N/A, P1=N/A, P2=N/A`）。

## ⑥ 可执行的下一步（请督导裁定与修订）

1. **需要 ARCH 修订（`ARCH-0001` 升版，建议 rev44）**：
   - 新增独立 `service` 层模块 **`ledger_close`**（`src/codist/ledger_close.py`，`component: ledger`，`layer: service`，上限 ≤400 行），专职承载 L4 收口清债投影（`stage=close` 确定性推导 + 七类受管债务聚合与损坏表 fail-closed，约 ~230 行，留足 ~170 行余量供多轮自评审修补与 T03 集成）。
   - `ledger_query.py`（392/400）保持专职 L3 历史查询与共享 `load_verified_events`/`ViewInputError`；`ledger_view.py`（384/400）仅增加 `TIERS=(1,2,3,4)`、`tier==4` 转发到 `ledger_close` 与 `CloseDebtProjection`（保持 ≤393/400 行）。
2. **同步修订 `DRW-0026`（T02 / T03 写集与声明）**：
   - 将 `src/codist/ledger_close.py` 纳入 T02 `created`（及 T03 `modified`）与派工白名单，重派 T02。
3. **本轮已探明的 2 项设计细节（供重派 T02 直接复用，省去踩坑）**：
   - **无需新增 CLI 开关**：`ledger view --tier 4` 从已验证账本 + `docs/plan.milestones.json` + 已注册图纸确定性推导 `stage == "close"`（符合 DRW-0026 §4 风险 4 且防止外参伪造 `close`），`docs/capability-baseline.json` 保持 `486 == 486` 零变动，`FROZEN_BASELINE_DIGEST` 无需联动修改。
   - **兼容 `tests/test_ledger_view.py:279`**：在 T03 对齐 `tests/test_ledger_view.py` 之前，`ledger.py` 可用 `metavar="{1,2,3,4}"` + `help="常规投影 {1,2,3}；4 仅限 stage=close"`，实测可让 `tests/test_ledger_view.py` 全部 27 条在 T02 阶段即全绿通过。
