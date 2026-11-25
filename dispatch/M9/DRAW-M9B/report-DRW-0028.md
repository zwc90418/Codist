STATUS: done

# DRW-0028 草稿交付报告（M9b-3：开工前预检 + 停机阶段简报）

## 1. 结论先行（供督导决策）

- **产物落点**：依 `dispatch/M9/DRAW-M9B/README.md` §7 硬规矩，图纸草稿落于 `dispatch/M9/DRAW-M9B/DRW-0028.draft.md`（纯 LF、无 BOM、75762 字节，`schema: codist/drawing@7`，未写 `confirmation`，未写入 `drawings/` 以免触发 `09-closure` 与 `12-review-debt` 误红）；待督导补齐干跑与占位后移入 `drawings/DRW-0028.md` 注册。
- **任务数与形态**：**4 个任务**（3 个 `build` + 1 个 `integration`：`T01` → `T02` → `T03` → `T04`，`entry: T01`），严格遵循「先 `preview`（喂给派发）、后 `brief`（消费派发结果）」顺序，全覆盖 `REQ-175`（`AC-201` c1–c5）与 `REQ-177`（`AC-203` c1–c4）共 9 个 case。
- **关于 `prerequisite` 写 `drawing_registered(DRW-0025, rev1)` 的机器口径说明**：
  - 实测 `src/codist/checklist.py:38` 的 `PREREQUISITES` 闭集仅含 `prd_registered / task_accepted / milestone_confirmed / package_installed`；若写 `drawing_registered(DRW-0025, rev1)` 会直接触发 `E_PREREQUISITE_UNKNOWN`（`block`）。同时 `src/codist/drawing_graph.py:63-66` 要求 `entry` 任务（`T01`）的 `depends_on` 必须为空数组。
  - 处置：按 `REQ-36` 规范跨图依赖写法，在 `T02.depends_on` 挂 `"DRW-0025/T05"`、在 `T03.depends_on` 挂 `"DRW-0025/T05"` 与 `"DRW-0025/T06"`（使 `drawing_graph.check_cross_dependency` 与 `supervisor_queue.dependencies` 均在机器侧强制校验 `DRW-0025` rev1 已注册且拓扑无环），并在 `T01.order_reason` 与正文显式注明对 `DRW-0025` rev1 的前置关系。
- **是否需要 `DRW-0025 amend`（`supervisor_wake.py` 钩子评估）**：
  - **结论：本图落地不阻塞于 `DRW-0025 amend`，已将 `src/codist/supervisor_wake.py` 列入 `forbidden`（零改动）。**
  - 具体核查依据：
    1. `supervisor_wake.py:187-188`（`_launch`）已直接读取 `dispatch/<target>/task_guidance.md` 并传入 `worker.prepare(..., guidance=...)`（`worker.py:251-252` 原生增量拼接），且对 `attempt=1` 零等待直发——因此 `T01` 无需改 `supervisor_wake.py`；
    2. `T02` 非常规派工校验三轴与完整禁写集后，可直接调用既有 `dispatch.check_axes` 与 `dispatch.request` 落账 `dispatch.requested`（不依赖 `supervisor_wake.start_dispatch`）；
    3. `T03`/`T04` 的四类简报触发（熔断 / `BLOCK_*` / 队列跑空 / `stage=close`）、在途收尾后落盘与 `wake_packet.json` 非交叠写序，可在 `src/codist/supervisor.py` 的 `_run`/`on_tick` 围绕 `wake.tick`/`queue_tick` 与 `wake.active` 编排完成，不改 `supervisor_wake.py`。
  - **可选后续 `DRW-0025 amend` 候选钩子（留档，不阻断本图）**：
    1. `src/codist/supervisor_wake.py:334` 的 `start_dispatch` 当前硬编码 `stage=submit.STAGE_CHAIN["code"][0]` 而忽略 `run.route["stage"]`（若未来需经 `start_dispatch` 统一派发非 `code` 阶段的非常规任务，需 `DRW-0025 amend` 改为读取 `run.route["stage"]`）；
    2. `WakeService.__init__` 当前未暴露可选 `on_brief` / `post_settle` 回调（仅当未来有绕过 `supervisor.py` 主循环而直接驱动 `WakeService` 的外部调用方也希望自动落盘 `dispatch/briefs/` 时，才需 `DRW-0025 amend`）。
- **模块与移交说明**：
  - 本图在 `architecture.modules[]` 声明 4 个模块：`supervisor_preview`（`planned`，`service`）、`supervisor_brief`（`planned`，`io`）、`supervisor`（`existing`，`cli`，396/400 行需先腾再增且显式 `add_argument` 禁止循环折叠）、`worker`（`existing`，`cli`，400/400 行仅 T04 在 `_protected` L59–L61 等量替换纳入 `dispatch/briefs/**`、净增 ≤0 行且不扩大模块边界）。
  - 机器块内已补 `handover` 两条（`supervisor` 自 `DRW-0025` 移交至 `DRW-0028/T01`、`supervisor_preview` 图内自 `T01` 移交至 `T02`，占位 `capability_ref: operator@2026-11-25:unattended-M9#DRW-0028-handover`，督导注册代签时可按需替换）。
  - `supervisor_brief` 属 `io` 层（严禁依赖 `service`/`cli`，含 `portability.py` 与 `supervisor_wake.py`），已在图纸约束其内置便携性防泄漏扫描。

## 2. 产物清单与任务绑定

- 图纸草稿：`dispatch/M9/DRAW-M9B/DRW-0028.draft.md`（纯 LF，无 BOM，75762 字节）
- 交付报告：`dispatch/M9/DRAW-M9B/report-DRW-0028.md`
- 钉值：
  - `prd`: `PRD-0001` rev40（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）
  - `architecture.arch`: `ARCH-0001` rev42（`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`，取自 `arch/REGISTRY.json` 最大 revision）
- 任务总数：**4**

| 任务 | kind | 模块（层） | 依赖 | REQ / AC 绑定 | 精确验收命令（9 条 PRD AC 命令逐字复用） |
|---|---|---|---|---|---|
| T01 | `build` | `supervisor_preview`（`service`）、`supervisor`（`cli`） | `[]` | `REQ-175` / `AC-201`（`c1`、`c2`） | `c1`: `{python} -m unittest tests.test_supervisor_preview.Preview.test_guidance_appended_without_hash_change`<br>`c2`: `{python} -m unittest tests.test_supervisor_preview.Preview.test_first_attempt_not_blocked` |
| T02 | `build` | `supervisor_preview`（`service`） | `["T01", "DRW-0025/T05"]` | `REQ-175` / `AC-201`（`c3`、`c4`、`c5`） | `c3`: `{python} -m unittest tests.test_supervisor_preview.Preview.test_custom_prompt_recorded`<br>`c4`: `{python} -m unittest tests.test_supervisor_preview.Preview.test_invalid_three_axes_rejected`<br>`c5`: `{python} -m unittest tests.test_supervisor_preview.Preview.test_weakened_denylist_rejected` |
| T03 | `build` | `supervisor_brief`（`io`）、`supervisor`（`cli`） | `["T02", "DRW-0025/T05", "DRW-0025/T06"]` | `REQ-177` / `AC-203`（`c1`、`c2`、`c3`） | `c1`: `{python} -m unittest tests.test_supervisor_briefs.Brief.test_four_triggers_after_inflight_finish`<br>`c2`: `{python} -m unittest tests.test_supervisor_briefs.Brief.test_second_trigger_creates_numbered_file`<br>`c3`: `{python} -m unittest tests.test_supervisor_briefs.Brief.test_no_credentials_or_abs_path` |
| T04 | `integration` | `supervisor_brief`（`io`）、`worker`（`cli`）、`supervisor`（`cli`） | `["T01", "T02", "T03"]` | `REQ-177` / `AC-203`（`c4` 并复跑 `EP-01`–`EP-05`） | `c4`: `{python} -m unittest tests.test_supervisor_briefs.Brief.test_worker_write_briefs_dir_rejected` |

## 3. `--stage list` 验收结果

执行命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0028.draft.md --json
```

- **退出码**：`2`
- **finding 代码计数**：共 2 条（schema / 键名 / REQ 引用 / AC 绑定 / 模块映射 / 分层 / 属主 / 跨图依赖 / 禁写集 / 任务图 / 自证 / 接线错误 **0 条**）：
  - `E_PLACEHOLDER_MISSING`（`block`）：`1` —— 督导侧注册前占位或评审记录（`reviews/DRW-0028.rev1.placeholder.json`），本轮禁止触碰 `reviews/`。（注：依 `README.md` §7 草稿存于 `dispatch/M9/DRAW-M9B/DRW-0028.draft.md`，移入 `drawings/DRW-0028.md` 后会按预期再出现督导侧干跑门 `E_DRY_RUN_MISSING`。）
  - `W_ARTIFACT_UNUSED_EXEMPT`（`warn`）：`1` —— 最终集成任务 `T04` 交付物 `D-01` 的合规 `not_consumed` 豁免提示。

原始 JSON 输出：

```json
[
  {
    "code": "E_PLACEHOLDER_MISSING",
    "severity": "block",
    "path": "/",
    "message": "DRW-0028 rev1 既没有占位（DRW-0028.rev1.placeholder.json）也没有评审记录（DRW-0028.rev1.review.json）：注册前必须落一条"
  },
  {
    "code": "W_ARTIFACT_UNUSED_EXEMPT",
    "severity": "warn",
    "path": "/tasks/3/deliverables/0/not_consumed",
    "message": "交付物 D-01 的产物无人消费已豁免：owner=worker，reason=T04 为本图最终集成收口任务，worker 禁写集扩展与简报/wake_packet 非交叠写序直接由 EP-05/W-06 与运行时派发链消费，本图内无更下游任务"
  }
]
```

## 4. `git status --porcelain` 中本轮改动的文件

本轮仅新建以下 2 个文件（未触碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`src/`、`tests/`、`.git` 及其他图纸）：

```text
?? dispatch/M9/DRAW-M9B/DRW-0028.draft.md
?? dispatch/M9/DRAW-M9B/report-DRW-0028.md
```

## 5. 待 ARCH 裁定

none（本图使用的 4 个模块 `supervisor_preview`、`supervisor_brief`、`supervisor`、`worker` 均已在 `ARCH-0001` rev42 中登记——前两者 `planned`、后两者 `existing`，零新造模块 id；层间依赖严格遵守 `io` 不依赖 `service`/`cli`）。
