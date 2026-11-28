drawing_hash: 826e1503e76f26962cd97b947214f5a7c7ea21d9eb9546fe2486519a6213f7b8
at: 2026-11-29T01:05:00+08:00
# 干跑记录：DRW-0045 rev1（单 fix-only 任务：worker 触发、宿主执行的评审桥）

## 为什么出这张图

codex 作为 worker 时自评审一直跑不通：`--sandbox workspace-write` 约束所有子进程，嵌套 codex 连不出网；
打开 `network_access` 后仍是 TLS 凭据错误；把 `CODEX_HOME` 放进工作区等于向 worker 暴露认证。
独立调查结论是「执行位置必须移到宿主」，于是新增 REQ-182 / AC-208，本图交付这条桥。
它是 M9 收口的前置：通道不修好，后面每张修复图的评审都会重复失败。

## 干跑发现与处置

| # | 干跑问题 | 处置 |
|---|---|---|
| 1 | `E_MODULE_UNREACHABLE` / `E_WIRING_UNREACHABLE`：`worker_prompt` 模块没有任何 wiring 端点触达 | 补 `W-04`（`entrypoint:EP-01 → worker_prompt#render_worker_prompt`）并在 `declarations.authority_of` 里声明该符号 |
| 2 | `E_WIRING_DANGLING`：`W-02` 的 `to=worker#execute_prepared` 解析不到 | 该符号同时补进 `declarations.authority_of`；`W-02` 与 `W-04` 的负例换成两条不同用例，避免复用同一条命令 |
| 3 | `E_STEP_INTENT`：red 步的 `expect` 没有点名真实调用边 | 改为点名 `entrypoint:EP-01` 与 `W-04`，并指 `tests/test_review_bridge.py` |
| 4 | `E_STEP_CASE_UNKNOWN` / `E_AC_CASE_UNPROVEN`：`expect` 里残留 AC-176，AC-208/c2 没有步骤点名 | 删掉 AC-176 的 case 引用，把 `AC-208/c1–c4` 逐条写进对应步骤的 `expect` |
| 5 | `E_CREATED_COVERAGE`：`expect` 里的 `tests/test_review_bridge` 与 `declarations.created` 的路径不同形 | 统一写 `.py` 全路径 |
| 6 | `E_DELIVERABLE_NO_REQ`：交付物回指 REQ-151 | 六个交付物的 `req_refs` 改为 REQ-182 |
| 7 | `E_DECISION_MISSING`：PRD rev44/45/46 都没有独立评审记录 | 跑 astra 只读评审三轮（r1 rev45 fail 4P1+3P2；r2 rev46 fail 3P1；r3 rev47 pass），落 `reviews/PRD-0001.rev47.review.json` |
| 8 | `E_IMPACT_HOLD` / `E_ALIGNMENT_REQUIRED`：`(PRD rev47, ARCH rev48)` 的冲击锥是 `degraded_unknown` | 补 `(43,47)`/`(44,47)`/`(45,47)`/`(46,47)` 的 impact@2 链；ARCH rev48 让 `worker-runtime` 认领 REQ-182，锥变 `complete` |
| 9 | `E_PLACEHOLDER_MISSING`：rev1 缺注册占位 | 落 `reviews/DRW-0045.rev1.placeholder.json`（登记目标里程碑 M9，收口前补 `@2` 报告） |
| 10 | 行数预算：`worker.py` 399/400、`worker_prompt.py` 396/400、`review_channel.py` 1351/1415 | 已写进 D-01/D-02/D-03 的 shape：worker 净增 0 行、worker_prompt ≤4 行、review_channel 不超 1415 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务，没有新增 build 任务、没有改 milestone、没有动 ADR/层/边/technology。
- 禁改清单（`supervisor_wake.py`、`ledger_store.py`、`.codist/agents.json`）不在任务写入范围内；回归跑道文件（`tests/test_review_channel.py`、`tests/test_worker_contract.py`、`tests/test_review_run_path.py`）声明为只跑不改。
- 通道组、模型、rubric 的来源仍是 `agents.json`（组/模型）与 `review_schema.RUBRIC`（rubric），本图没有新增第二套选组逻辑。
- `AC-208` 四个 case 各自指向唯一的 unittest 目标，且由本图 T01 新建 `tests/test_review_bridge.py` 交付；交付前 `E_AC_UNREACHABLE` 只是警告。
