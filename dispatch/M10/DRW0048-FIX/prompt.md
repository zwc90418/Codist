# M10 首图修复 B：`DRW-0048` rev2（关 astra 指出的图纸合同 P1/P2）→ 重签干跑收据 → `list` 门清零

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本轮只改**图纸机器块与干跑收据**，不写实现、不注册、不 Git、不自评审。

## 事实（先自己复核一遍，别信我的话）

- 仓库 `F:\codist`；每条命令前设 `$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'`，统一 `py -X utf8`。
- 前一轮 worker 已把 PRD 升到 **rev50**、ARCH **rev51**、plan **rev34**（先跑 `py -X utf8 -m codist prd check prd/PRD-0001.md`、`arch check arch/ARCH-0001.md`、`milestones check --now <current>` 确认；**若 revision 不是 50/51/34，立刻写 blocked.md 停下报告**）。
- PRD rev50 与你相关的六处变更：`grant.recorded` 是**四**必填（`object/reason/expires_at/authorization`）+ 新增可选 `scope`，`grant.revoked.grant_id` 取被撤 `grant.recorded` 的 `seq`；码名统一 **`BLOCK_NO_ROUTE`**、码表版本从显式 `block_code_table` 字段读；`drawing.closed` 只增可选 `basis`；预检从真实 `worker run` 入口拦；REQ-184 只影响 T01 之外的图，不在本图验收。
- 图纸现状：`drawings/DRW-0048.md` rev1，钉 PRD rev48 / plan rev32，4 任务 16 案例，`drawing check` 当前只剩一条 `E_DECISION_MISSING /prd`（PRD rev48 没有独立评审记录——这条由督导在本轮之后写，**不是你要修的**）。
- 待办清单以 `dispatch/DRW-0048/astra-prd48-r1.md` 的 P1 第 3/4/5/6 条与 P2 第 1 条为准（grant 形状、basis 写集、第 9 码、预检派工点、干跑时间倒填）。

## 禁区

- 不改 `prd/**`、`arch/**`、`src/**`、`tests/**`、`reqdiscuss/**`、`ledger/**`、`docs/**`。
- 不注册（不跑 `drawing check --stage full`）；不跑 `codex exec`；不 Git。
- 不为过门删步骤、删 case、把负例改成正例；不发明字段（机器块只写 `codist/drawing@7` 允许的键）。

## 要做的事

1. **跟 pin**：`prd.revision` 49 → **50**；`prerequisite` 里 `prd_registered(PRD-0001,49)` → `50`；若机器块有 `plan`/`arch` 版本字段，同步到 plan rev34 / ARCH rev51。`revision` 1 → **2**。
2. **T01（REQ-201 grant）**：`declarations.authority_of`/`deliverables` 与 `wiring` 的写集加入 `src/codist/ledger_shapes.py`（`grant.recorded` 增可选 `scope` + 深验），并写清与 `grant.revoked.grant_id` 的关联；删掉或改写 `X-02` 那条"REQ-184 分配重新变红"的验收（REQ-184 不在本图 scope，不能顺手验收），换成 REQ-201 自己的反例（缺 capability_ref 拒 / 非 supervisor 拒 / 未知 scope.kind 拒）。`wiring.to` 必须指向某个任务 `authority_of` 里真实声明的符号。
3. **T02（REQ-186 basis）**：写集加入 `src/codist/ledger_shapes.py`（`drawing.closed` 可选 `basis`）与 `src/codist/closure.py`（收口报告消费者），保留 `src/codist/drawing.py`；新增一条步骤/交付物：按 `dispatch/M9/historical-close/manifest.json`（21 个 drawing_id + 各自依据）逐个 `drawing close --basis …`，收口报告核数一致；并在 case 里把"21 图一次授权"落成可判形式（manifest 条数、事件条数、basis 三种取值）。
4. **T03（REQ-190 第 9 码）**：写集加入 `src/codist/flow_model.py`（8 码口径版本化为 `BLOCK_CODE_TABLE@2` 或等价常量）、`src/codist/supervisor_judge.py`（任务子集判定）；补齐 `task.scope`、档 4 案例、重派清单与简报的同步步骤；`W-05` 拆成两条：负例验证 `E_FIELD_OUT_OF_RANGE`，正例单独验"9 码口径下新码合法"（不要用正例自称验证了负例）。
5. **T04（REQ-192 预检派工）**：写集加入 `src/codist/worker.py`（选组/探通道**之前**消费预检）与配置读侧（`arch.line_limit` 生效行限）；步骤必须从**真实派工入口**验证（预检不过不起通道、不扣次数、子进程 TEMP 指向仓外），不能只测 `doctor.py`。
6. **重签干跑**：重写 `dispatch/DRW-0048/dry-run.md`：`drawing_hash` 必须等于校验器对**新机器块**算出的 hash（读 `src/codist/dry_run.py` 用的同一个函数/口径，别自己发明），`at` 取**当前真实时刻**（必须早于注册时刻，本轮不注册），保留 `# 干跑结论：有缺口` / `## 缺口清单` 编号项 / `## 处置` 逐行对应、无 未处置/待定/TODO/open。
7. **新占位**：用 `codist.review_placeholder.make_placeholder` 生成 `reviews/DRW-0048.rev2.placeholder.json`（别手写；rev1 占位保留）。
8. **自检到 0**：`py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md`（允许只剩 `E_DECISION_MISSING /prd`，其它必须 0）；`python -c` 复算 `drawing_hash` 与干跑一致；`git status --porcelain` 只出现 `drawings/DRW-0048.md`、`dispatch/DRW-0048/dry-run.md`、`reviews/DRW-0048.rev2.placeholder.json`。

## 收尾

写 `dispatch/DRW-0048/repair-report.md`：逐条列出 astra 的 5 条 → 落在哪个任务/字段 → 改后 `drawing check --stage list` 输出（命令 + exit code）→ `drawing_hash` 值 → `git status` 摘要。做不下去就写 `dispatch/DRW-0048/repair-blocked.md`（`STATUS: blocked` + 卡在哪个对象的哪条规则）并停。
