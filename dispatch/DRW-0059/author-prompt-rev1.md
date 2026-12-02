# 图纸起草合同：DRW-0059 rev1（M10B 督导消费：受审清单、暂停恢复、重派与预检接线）

本班职责：起草**一张可注册的图纸候选**。你**只**写两个文件：

- `dispatch/DRW-0059/DRW-0059.rev1.md`（图纸候选：散文 + 完整 `codist-drawing` 机器块）
- `dispatch/DRW-0059/author-report.md`（回执）

**其余一律只读**：不改 `src/**`、`tests/**`、`drawings/**`、`prd/**`、`arch/**`、`ledger/**`、`reviews/**`、`dispatch/**` 下任何其它文件。不注册、不写账本、不签名、不跑全量 discover。

## 0. 先读（全部只读）

1. `prd/PRD-0001.md` 机器块里 `REQ-203/AC-229`、`REQ-204/AC-230`、`REQ-205/AC-231` 原文（逐字）。
2. `docs/M10-BACKLOG.md`（D 段运行时缺陷、F 段施工顺序）与 `docs/HANDOFF_TWO_MACHINES.md` 状态段里与派工/暂停/重派相关的条目。
3. `src/codist/code_bundle.py`（168 行）、`src/codist/deferred_resume.py`（244 行）、`src/codist/supervisor_wake.py`、`supervisor_judge.py`、`supervisor_preflight` 相关文件、`supervisor.py`、`supervisor_loop.py`；`tests/test_code_bundle.py`、`tests/test_deferred_resume.py`、`tests/test_supervisor_wake.py`。
4. `drawings/DRW-0054.md`、`drawings/DRW-0057.md` —— 机器块格式模板（任务键、steps/run、deliverables、traces、touches、declarations、`architecture.entrypoints`/`wiring`）。
5. `drawings/DRW-0029.md`、`drawings/DRW-0025.md` —— 已有 supervisor 入口 EP 的引用写法（**复用既有 EP 用 ref，不要重复造**）。
6. `arch/ARCH-0001.md` modules/layers 段与 `arch/ratchet.json`（行数基线 = 实测；多数 supervisor 模块恰好 400 行，净增必须在图纸里声明预算并说明为何不能进新文件）。

## 1. 图纸内容硬要求

- `schema:"codist/drawing@7"`、`drawing_id:"DRW-0059"`、`revision:1`、`milestone:"M10B"`、`entry:"T01"`。
- `prd` 钉 `{"id":"PRD-0001","rev":52,"hash":"8b10072bd2171fd01043e8e3a922247ba716b01545ec5fb5bbe186ac0dab97c7"}`；
  `architecture.arch` 钉 `{"arch_id":"ARCH-0001","revision":67,"hash":"9006e740ed1d41a857faa2bce5ce052db52104061e7a653adf8da5de0d106133"}`。
- `scope.req_refs`: `["REQ-203","REQ-204","REQ-205"]`；`scope.ac_refs`: `["AC-229","AC-230","AC-231"]`。
- 三个任务，按职责切分：
  - `T01`（AC-229）：宿主自己确定性生成受审清单——在请求通过身份/轮次/重放检查之后、调用评审之前，从本轮基线与真实变更生成清单（受审文件哈希集、diff 哈希、代码事实），原子发布并回读校验；同请求重放逐字节相同；材料变更后旧清单与旧报告判 stale；缺清单不得退回裸文件。**清单内容只能来自真实变更，禁止用图纸声明的写集冒充。**
  - `T02`（AC-230）：暂停后裁决恢复——把终态、该次裁决与下一步允许动作绑定（派工标识、运行标识、结束序号、图版与任务），形成可重放只读折叠：无匹配裁决继续停、拒绝不派、获准才走下一合法动作；重复请求/冷启动/别任务裁决不得多派；新一轮用新派工标识，不改写旧结束事件。
  - `T03`（AC-231）：常驻督导消费既有两个入口——显式重派（REQ-190 目标参数）与预检注入的仓外临时目录；锁内重验账本头、活动图版、现行任务、写集、在飞、冻结、预算与档四；**不改图队列 schema、不新增任务状态或事件类型**。
- 10 条 case 的 `run.cmd` **逐字**照 PRD，`run.id` 从 `C-01` 连续，`expect_exit: 0`：
  - AC-229：`tests.test_supervisor_bundle.BundleProducer.test_bundle_is_built_from_real_changes` / `test_same_request_replays_identical_bytes` / `test_changed_material_invalidates_old_bundle`
  - AC-230：`tests.test_supervisor_resume.Resume.test_no_decision_keeps_paused` / `test_denied_does_not_dispatch` / `test_granted_resumes_once_and_is_idempotent`
  - AC-231：`tests.test_supervisor_dispatch_wiring.DispatchWiring.test_daemon_passes_dispatch_target` / `test_subprocess_temp_outside_repo` / `test_unreadable_dispatch_dir_does_not_block` / `test_protected_tree_still_fails_closed`
- `writes`/`touches`/`deliverables` 精确到文件，交付物带 `req_refs`。**400 行封顶**：`supervisor.py`、`supervisor_loop.py`、`supervisor_wake.py`、`supervisor_judge.py` 等已接近/等于上限，新逻辑优先新起模块（例如 `supervisor_dispatch_wiring.py`、`supervisor_resume.py`），并在图纸里逐文件写净增/净减预算。
- `forbidden` 写清：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`src/codist/review*.py`（并行图 DRW-0056 写集）、`src/codist/closure*.py`、`src/codist/drawing*.py`（并行图 DRW-0058 写集）、`channel_adapter.py`、`worker.py`、`process_tree.py`。
- 边界（写进 `must_not` 或 step `expect`）：① 不新增事件类型、不改队列 schema、不新增任务状态；② 不改 `review.waived`/`closure` 语义；③ 不把「现在红的整套件」当永久负例；④ 恢复链路必须无匹配裁决就继续停（fail-closed），不得默认放行；⑤ 重派入口必须走既有守卫，不得绕过锁内重验。
- 必须有一节写**回填/退役**：新恢复路径上线后旧「重放派工结束事件导致再次停机」的行为如何不被消费；旧路径是否保留开关（不得保留可放行旧行为）。

## 2. 自证（命令与退出码原样写进回执）

在仓根 `F:\codist`（`$env:PYTHONPATH='F:\codist\src'`）：

1. `py -X utf8 -m codist.drawing check dispatch/DRW-0059/DRW-0059.rev1.md --root . --stage list`
   目标：**只剩一条** `E_PLACEHOLDER_MISSING`，其余零 finding。
2. `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0。
3. 量 `supervisor_*.py`、`code_bundle.py`、`deferred_resume.py` 当前行数，回执里给预算表。

## 3. 回执 `dispatch/DRW-0059/author-report.md`

结论先行 → 每个任务覆盖哪几条 AC/case（逐条）→ 10 条 case 命令与 PRD 原文一致性自查表 → 行数预算表 → `drawing check`/`arch check` 实际输出 → 回填/退役计划在哪一节 → `git status --porcelain` 只出现你写的两个文件。
