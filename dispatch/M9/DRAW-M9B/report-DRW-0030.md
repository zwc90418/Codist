STATUS: done

# DRW-0030 草稿交付报告（M9b-5：仓外租约与会话交接 + 临时单独任务）

## 1. 结论先行（供督导决策）

- **产物落点**：依 `dispatch/M9/DRAW-M9B/README.md` §7 硬规矩，图纸草稿落于 `dispatch/M9/DRAW-M9B/DRW-0030.draft.md`（纯 LF、无 BOM、85977 字节、1429 行，`schema: codist/drawing@7`，未写 `confirmation`，未写入 `drawings/` 以免触发 `09-closure` 与 `12-review-debt` 误红）；待督导补齐干跑与占位后移入 `drawings/DRW-0030.md` 注册。
- **任务数与形态**：**4 个任务**（3 个 `build` + 1 个 `integration`：`T01` → `T02` / `T03` → `T04`，`entry: T01`），全覆盖 `REQ-180`（`AC-206` c1–c4，并同步兜住 `REQ-11` 下 `AC-17`/`AC-45` 两条人工判据的交接语义）与 `REQ-181`（`AC-207` c1–c4）共 **8 个机器 case**，全部命令逐字照 PRD。
- **ARCH rev42 对齐与分层纪律**：
  - 按 `arch/REGISTRY.json` 最新条目（rev42，账本 seq 446）钉 `architecture.arch`；`supervisor_lease`（`io`）、`supervisor_handover`（`domain`）、`supervisor_adhoc`（`service`）均已登记为 `planned`，`supervisor`（`cli`）为 `existing`，零新造模块 id。
  - 严格守层：`supervisor_handover`（`domain`）不依赖 `io`/`service`/`cli`（不导入 `supervisor_lease`，零磁盘与墙钟读取）；`supervisor_lease`（`io`）不依赖 `service`/`cli`；`supervisor_adhoc`（`service`）不依赖 `cli`；三新建模块均严格 ≤400 行。
  - `src/codist/supervisor.py`（当前 396/400 行）按先腾再增严控 ≤400 行，所有新增子命令与开关（`handover`、`pause`、`adhoc`）显式逐个声明 `add_argument`（禁止循环折叠，防 D-CH21），并同步登记 `docs/capability-baseline.json`。
  - 机器块内已声明 2 条 `handover`（`supervisor` 移交至 `DRW-0030/T01`、`supervisor_adhoc` 图内移交至 `T04`，占位 `capability_ref: operator@2026-11-25:unattended-M9#DRW-0030-handover`，督导注册代签时可按需替换）。
  - `src/codist/supervisor_queue.py`、`src/codist/supervisor_wake.py`、`src/codist/supervisor_loop.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py` 均列入 `forbidden`（零改动；`supervisor.handover`、`capability.denied`、`dispatch.requested/started/ended` 已在 `ledger_core`/`ledger_shapes` 完整登记），跨图前置通过 `T03.depends_on: ["T01", "DRW-0025/T05"]` 与 `T04.depends_on: ["T01", "T02", "T03", "DRW-0025/T04", "DRW-0025/T05"]` 机器声明。
- **`must_not` 五条硬红线全部锁定**：① `lease.json` 必须落 `$CODIST_HOME/runtime/<项目>/` 仓外运行时目录、不得进工作树且不泄漏 `lease_key`；② 交接不得停机重启循环、无成对 `loop.stopped`/`loop.started`；③ 交接与拒绝事件必须走账本 CLI 落账、禁手改 JSON/JSONL；④ `adhoc` 不得账外私派、禁督导亲自写，写类必须先排空 + 有 `REQ-140`/`REQ-149` 合法写权（独占不授权）；⑤ 临时任务确认前主队列一步不动、确认后只恢复原图与下一合法任务一次、不得连推且不误报主任务禁写集。

## 2. 产物清单与任务绑定

- 图纸草稿：`dispatch/M9/DRAW-M9B/DRW-0030.draft.md`（纯 LF，无 BOM，85977 字节，1429 行）
- 交付报告：`dispatch/M9/DRAW-M9B/report-DRW-0030.md`
- 钉值：
  - `prd`: `PRD-0001` rev40（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）
  - `architecture.arch`: `ARCH-0001` rev42（`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`，取自 `arch/REGISTRY.json` 最大 revision）
- 任务总数：**4**

| 任务 | kind | 模块（层） | 依赖 | REQ / AC 绑定 | 精确验收命令（8 条 PRD AC 命令逐字复用） |
|---|---|---|---|---|---|
| T01 | `build` | `supervisor_lease`（`io`）、`supervisor`（`cli`） | `[]` | `REQ-180` / `AC-206`（`c1`、`c2`） | `c1`: `{python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch`<br>`c2`: `{python} -m unittest tests.test_supervisor_handover.Lease.test_same_session_second_project_rejected` |
| T02 | `build` | `supervisor_handover`（`domain`）、`supervisor`（`cli`） | `["T01"]` | `REQ-180` / `AC-206`（`c3`、`c4`，兜住 `AC-17`/`AC-45`） | `c3`: `{python} -m unittest tests.test_supervisor_handover.Handover.test_warm_check_refuses_then_succeeds_with_legacy_view_compat`<br>`c4`: `{python} -m unittest tests.test_supervisor_handover.Handover.test_cold_takeover_requires_auth_then_succeeds` |
| T03 | `build` | `supervisor_adhoc`（`service`）、`supervisor`（`cli`） | `["T01", "DRW-0025/T05"]` | `REQ-181` / `AC-207`（`c1`、`c2`、`c4`） | `c1`: `{python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_reuses_best_channel_and_events`<br>`c2`: `{python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_readonly_concurrent`<br>`c4`: `{python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_drained_without_write_authority_rejected` |
| T04 | `integration` | `supervisor_adhoc`（`service`）、`supervisor`（`cli`） | `["T01", "T02", "T03", "DRW-0025/T04", "DRW-0025/T05"]` | `REQ-181` / `AC-207`（收口 `c3`、`c4` 并全图回归 `EP-01`–`EP-06`） | `c3`: `{python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_write_drain_exec_and_confirmed_resume_once`<br>`c4`: `{python} -m unittest tests.test_supervisor_adhoc.Adhoc.test_drained_without_write_authority_rejected`（+ 全图回归 `EP-01`–`EP-05`、`AC-207/c2`） |

## 3. `--stage list` 验收结果

执行命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0030.draft.md --json
```

- **退出码**：`2`
- **finding 代码计数**：共 2 条（schema / 键名 / REQ 引用 / AC 绑定 / AC case 点名 / 模块映射 / 分层 / 属主与 handover / 跨图依赖 / 禁写集 / 任务图 / 集成入口覆盖 / 自证 / 接线错误 **0 条**）：
  - `E_PLACEHOLDER_MISSING`（`block`）：`1` —— 督导侧注册前占位或评审记录（`reviews/DRW-0030.rev1.placeholder.json`），本轮禁止触碰 `reviews/`。（注：依 `README.md` §7 草稿存于 `dispatch/M9/DRAW-M9B/DRW-0030.draft.md`，待督导移入 `drawings/DRW-0030.md` 后会按预期再出现督导侧干跑门 `E_DRY_RUN_MISSING`。）
  - `W_ARTIFACT_UNUSED_EXEMPT`（`warn`）：`1` —— 最终集成任务 `T04` 交付物 `D-01` 的合规 `not_consumed` 豁免提示。

原始 JSON 输出：

```json
[
  {
    "code": "E_PLACEHOLDER_MISSING",
    "severity": "block",
    "path": "/",
    "message": "DRW-0030 rev1 既没有占位（DRW-0030.rev1.placeholder.json）也没有评审记录（DRW-0030.rev1.review.json）：注册前必须落一条"
  },
  {
    "code": "W_ARTIFACT_UNUSED_EXEMPT",
    "severity": "warn",
    "path": "/tasks/3/deliverables/0/not_consumed",
    "message": "交付物 D-01 的产物无人消费已豁免：owner=supervisor_adhoc，reason=T04 为本图最终集成收口任务，排空独占、禁写集隔离与确认后恢复一次协调器直接由 EP-06/W-06 与督导运行时消费，本图内无更下游任务"
  }
]
```

## 4. `git status --porcelain` 中本轮改动的文件

本轮仅新建以下 2 个文件（未触碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`src/`、`tests/`、`.git` 及其他图纸；工作区中其他未提交条目系前序任务遗留，本轮零触碰）：

```text
?? dispatch/M9/DRAW-M9B/DRW-0030.draft.md
?? dispatch/M9/DRAW-M9B/report-DRW-0030.md
```

## 5. 待 ARCH 裁定

none（本图声明的 4 个模块 `supervisor_lease`、`supervisor_handover`、`supervisor_adhoc` 与 `supervisor` 均已在 `ARCH-0001` rev42 中登记——前三者为 `planned`（层分别为 `io`、`domain`、`service`），后者为 `existing`（`cli` 层），零新造模块 id；层间依赖与 `deliverables[].consumes` 全部严格遵守 `domain` 不依赖 `io`/`service`/`cli`、`io` 不依赖 `service`/`cli`、`service` 不依赖 `cli`）。
