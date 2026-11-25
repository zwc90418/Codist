STATUS: done

# DRW-0029 草稿交付报告（M9b-4：代决权与四禁区、未收敛阶梯、判断接口与单动作 tick）

## 1. 结论先行（供督导决策）

- **产物落点**：依 `dispatch/M9/DRAW-M9B/README.md` §7 硬规矩，图纸草稿落于 `dispatch/M9/DRAW-M9B/DRW-0029.draft.md`（纯 LF、无 BOM、95934 字节、1690 行，`schema: codist/drawing@7`，未写 `confirmation`，未写入 `drawings/` 以免触发 `09-closure` 与 `12-review-debt` 误红）；待督导补齐干跑与占位后移入 `drawings/DRW-0029.md` 注册。
- **任务数与形态**：**5 个任务**（4 个 `build` + 1 个 `integration`：`T01` → `T02`/`T04` → `T03` → `T05`，`entry: T01`），全覆盖 `REQ-178`（`AC-204` c1–c5）、`REQ-179`（`AC-205` c1–c5）、`REQ-08`（`AC-13`）与 `REQ-11`（`AC-16` 及授权裁决三层落账）共 **12 条验收项**。
- **`REQ-11` 分工边界**：已在前言、范围表、任务与已知风险中显式锁定——`REQ-11` 的 `AC-17` / `AC-45`（督导会话交接 `supervisor.handover`）**不归本图**，归 `DRW-0030` 的交接任务证；本图只落 `AC-16`（可替换离线判断接口 `supervisor_judge`）与授权裁决 REQ-11 三层落账投影。
- **ARCH rev42 对齐与分层纪律**：
  - 按 `arch/REGISTRY.json` 最新条目（rev42，账本 seq 446）钉 `architecture.arch`；`supervisor_judge`、`supervisor_authority`、`supervisor_converge` 均已于 ARCH rev41 登记为 `planned`（`layer: domain`，`component: supervisor`），零新造模块 id。
  - 三个新域模块严格守住 `domain` 层边界（不导入 `service`/`io`/`cli`，不直接读盘/读墙钟/落账，单文件 ≤400 行），落账编排与 `dry-run --ticks 1` 收口在 `supervisor`（`cli` 层，396/400 行，先腾再增严控 ≤400 行、显式 `add_argument` 禁止循环折叠，同步更新 `docs/capability-baseline.json`）。
  - 机器块内已声明 3 条 `handover`（`supervisor` 移交至 `DRW-0029/T01`、`supervisor_authority` 图内移交至 `T03`、`supervisor_converge` 图内移交至 `T05`，占位 `capability_ref: operator@2026-11-25:unattended-M9#DRW-0029-handover`，督导注册代签时可按需替换）。
  - `src/codist/supervisor_wake.py`、`src/codist/ledger_view.py`、`src/codist/ledger_query.py` 均列入 `forbidden`（零改动），跨图前置通过 `T03.depends_on: ["T02", "DRW-0026/T03"]` 与 `T04.depends_on: ["T01", "DRW-0025/T04", "DRW-0025/T05"]` 机器声明。

## 2. 产物清单与任务绑定

- 图纸草稿：`dispatch/M9/DRAW-M9B/DRW-0029.draft.md`（纯 LF，无 BOM，95934 字节，1690 行）
- 交付报告：`dispatch/M9/DRAW-M9B/report-DRW-0029.md`
- 钉值：
  - `prd`: `PRD-0001` rev40（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）
  - `architecture.arch`: `ARCH-0001` rev42（`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`，取自 `arch/REGISTRY.json` 最大 revision）
- 任务总数：**5**

| 任务 | kind | 模块（层） | 依赖 | REQ / AC 绑定 | 精确验收命令（12 条 PRD AC 命令逐字复用） |
|---|---|---|---|---|---|
| T01 | `build` | `supervisor_judge`（`domain`）、`supervisor`（`cli`） | `[]` | `REQ-11` / `AC-16`、`REQ-08` / `AC-13` | `AC-16`: `{python} -m unittest tests.test_supervisor_judge`<br>`AC-13`: `{python} -m codist.supervisor dry-run --ticks 1` |
| T02 | `build` | `supervisor_authority`（`domain`） | `["T01"]` | `REQ-178` / `AC-204`（`c1`） | `c1`: `{python} -m unittest tests.test_supervisor_authority.Denied.test_four_zones_blocked` |
| T03 | `build` | `supervisor_authority`（`domain`）、`supervisor`（`cli`） | `["T02", "DRW-0026/T03"]` | `REQ-178` / `AC-204`（`c2`、`c3`、`c4`、`c5`）、`REQ-11`（三层落账） | `c2`: `{python} -m unittest tests.test_supervisor_authority.LedgerView.test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt`<br>`c3`: `{python} -m unittest tests.test_supervisor_authority.Denied.test_no_self_signed_review`<br>`c4`: `{python} -m unittest tests.test_supervisor_authority.Denied.test_supervisor_direct_code_edit_rejected`<br>`c5`: `{python} -m unittest tests.test_supervisor_authority.Allowed.test_authorized_prd_arch_neighbor_and_repair_exception` |
| T04 | `build` | `supervisor_converge`（`domain`） | `["T01", "DRW-0025/T04", "DRW-0025/T05"]` | `REQ-179` / `AC-205`（`c1`、`c2`、`c5`） | `c1`: `{python} -m unittest tests.test_supervisor_converge.Ladder.test_cumulative_k_with_intervening_convergence_blocks_resend`<br>`c2`: `{python} -m unittest tests.test_supervisor_converge.Ladder.test_repair_and_deferred_paths`<br>`c5`: `{python} -m unittest tests.test_supervisor_converge.Ladder.test_round_key_dedup_and_reset` |
| T05 | `integration` | `supervisor_converge`（`domain`）、`supervisor`（`cli`） | `["T01", "T02", "T03", "T04"]` | `REQ-179` / `AC-205`（`c3`、`c4` 并全图回归 `EP-01`–`EP-06`） | `c3`: `{python} -m unittest tests.test_supervisor_converge.Ladder.test_post_intervention_reset_and_second_nonconvergence_blocks`<br>`c4`: `{python} -m unittest tests.test_supervisor_converge.Ladder.test_amend_budget_exhausted_blocks` |

## 3. `--stage list` 验收结果

执行命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0029.draft.md --json
```

- **退出码**：`2`
- **finding 代码计数**：共 2 条（schema / 键名 / REQ 引用 / AC 绑定 / 模块映射 / 分层 / 属主 / 跨图依赖 / 禁写集 / 任务图 / 集成入口覆盖 / 自证 / 接线错误 **0 条**）：
  - `E_PLACEHOLDER_MISSING`（`block`）：`1` —— 督导侧注册前占位或评审记录（`reviews/DRW-0029.rev1.placeholder.json`），本轮禁止触碰 `reviews/`。（注：依 `README.md` §7 草稿存于 `dispatch/M9/DRAW-M9B/DRW-0029.draft.md`，待督导移入 `drawings/DRW-0029.md` 后会按预期出现督导侧干跑门 `E_DRY_RUN_MISSING`。）
  - `W_ARTIFACT_UNUSED_EXEMPT`（`warn`）：`1` —— 最终集成任务 `T05` 交付物 `D-01` 的合规 `not_consumed` 豁免提示。

原始 JSON 输出：

```json
[
  {
    "code": "E_PLACEHOLDER_MISSING",
    "severity": "block",
    "path": "/",
    "message": "DRW-0029 rev1 既没有占位（DRW-0029.rev1.placeholder.json）也没有评审记录（DRW-0029.rev1.review.json）：注册前必须落一条"
  },
  {
    "code": "W_ARTIFACT_UNUSED_EXEMPT",
    "severity": "warn",
    "path": "/tasks/4/deliverables/0/not_consumed",
    "message": "交付物 D-01 的产物无人消费已豁免：owner=supervisor_converge，reason=T05 为本图最终集成收口任务，BLOCK_AMEND_BUDGET 联锁停机与 BLOCK_* 防绕过守卫直接由 EP-07/W-07 与督导运行时消费，本图内无更下游任务"
  }
]
```

## 4. `git status --porcelain` 中本轮改动的文件

本轮仅新建以下 2 个文件（未触碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`src/`、`tests/`、`.git` 及其他图纸；工作区中其他既有未提交变更系前序任务遗留，本轮零触碰）：

```text
?? dispatch/M9/DRAW-M9B/DRW-0029.draft.md
?? dispatch/M9/DRAW-M9B/report-DRW-0029.md
```

## 5. 待 ARCH 裁定

none（本图声明的 4 个模块 `supervisor_judge`、`supervisor_authority`、`supervisor_converge` 与 `supervisor` 均已在 `ARCH-0001` rev42 中登记——前三者于 rev41 登记为 `planned` / `domain` 层，后者为 `existing` / `cli` 层，零新造模块 id；层间依赖与 `deliverables[].consumes` 全部严格遵守 `domain` 不依赖 `service`/`io`/`cli`）。
