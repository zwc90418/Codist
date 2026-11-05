# M4.2 施工派工：设计链架构门（worker 会话）

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`，HEAD `eafb6cf`，账本 **170** 条。
> 本轮目标：把 M4 的**设计链架构门**落地——`arch@3`、`plan-milestones@2`、`impact@1`、`placeholder@1`，
> 让 ARCH rev4 候选在**临时副本**里可注册，并让 `arch check` / `milestones check` / 图纸检查全绿。
> 真实账本由督导在你交付并复核后写。评审只有一条通道：**codex 只读**（`gpt-6-astra`，`high`），必须到 `P0=0 / P1=0`。

## 0 硬边界（违反即返工）

1. **不写真实账本**：`ledger/**` 一行都不许改，真实账本必须保持 **170** 条（`Get-Content ledger/current.jsonl | Measure-Object -Line`）。所有注册/确认只在**临时副本**里演练。
2. **不提交 Git、不 push**；工作树留给督导复核后提交。
3. **不改已注册产物**：`prd/**`、`drawings/**`、`arch/ARCH-0001.md` 保持原样（rev3）；`docs/plan.milestones.json` 保持 rev9 原样。ARCH rev4 候选写到 `dispatch/M4/A2/ARCH-0001.rev4.md`；计划草案候选写到 `dispatch/M4/A2/MILESTONES.rev10.draft.md`。督导复核后再提升为正式文件并注册。
4. **不改历史事件**、不重收口 M1/M2/M3、**不跑 `closure check`**（会写脏一次性夹具）。夹具隔离是下一轮 A3，不在本轮。
5. 不碰 `tests/fixtures/{close-cycle,amend-cycle,scope-change}`；不改已有测试夹具的语义。
6. 每个新 pwsh 先 `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；解释器用 `py -3`（裸 `python` 是 WindowsApps 别名，不可用）。全量测试命令：`py -3 -m unittest discover -s tests -t .`。
7. **失败就停**：写 `dispatch/M4/A2/blocked.md`（卡在哪个对象、哪条规则、需要什么决定）并在 `DONE.md` 记 `status: blocked`；不要改 PRD/图纸来“绕开”门。

## 1 现状（2026-11-05 实测，先自己复核再动手）

| 对象 | 值 |
|---|---|
| PRD | `PRD-0001` **rev19**（`8cca728b31a0fecb08fd4f937350571430bb69eb4e004ed33e2e774d5b55ea41`），**101 REQ / 125 AC** |
| M4 范围 | REQ-72 + REQ-91…101（共 12 条），AC-110…125 已注册 |
| 账本 | **170**；seq167 PRD rev18、seq168 plan rev8、seq169 PRD rev19、seq170 plan rev9 |
| 计划 | `docs/plan.milestones.json` plan **rev9**（`codist/plan-milestones@1`，无 arch 块）；`milestones.confirmed` 18 条 |
| ARCH | `ARCH-0001` **rev3**（`codist/arch@2`，pin PRD rev17），`arch.registered` seq152；`arch check` 当前红：`E_ARCH_PRD_NOT_LATEST` |
| 图 | 12 张；其中 6 张 `@6` 钉 ARCH rev3：`DRW-0001` r28、`0002` r25、`0003` r16、`0011`/`0012`/`0013` r1；其余 `@4/@5` 无 pin |
| 已知门 | `plan --check` / `milestones check` / `claims --strict` / `sources check` / `sources check --prd` / `prd_revision scan` / `ledger verify --full` 全 0；12 图 `--stage list` 全 0；全量 **1809 tests OK** |
| 需求原文 | `reqdiscuss/codist/2026-11-05-architecture-milestones.md`（16 节，§2–§14 进 PRD） |

**必读顺序**（读完再写第一行代码）：
1. 本文件；2. `reqdiscuss/codist/2026-11-05-architecture-milestones.md`；3. `prd/PRD-0001.md` 的 REQ-91…101 与 AC-110…125（机器块在文末）；4. `docs/TODO.md` 的「M4 状态」与「校验器缺两条码」；5. `dispatch/PRE-M4/design-notes.md`；6. `src/codist/arch_{schema,model,layers,evidence,register,drivers,ratchet}.py`、`src/codist/milestones.py`、`src/codist/plan_model.py`、`src/codist/drawing_arch_pin.py`、`src/codist/closure.py`（`_needs_isolation` 与门位置）、`src/codist/dispatch.py`、`src/codist/note.py`、`src/codist/ledger_core.py`（`EVENT_TYPES`/`validate_payload`）。

## 2 本轮范围（M4.2）

### A. 设计文档（0 事件，必须先写）

`dispatch/M4/A2/design.md`，至少包含：

1. **对照表**：REQ-72、REQ-91…101 每条 → 覆盖方式（机器门/记录/只读命令/测试）→ AC 编号；哪些**不做**及理由；哪些**顺延**到 A3/M5 及到期。表没写清不算定稿。
2. **契约形状**（逐字段）：`codist/arch@3`、`codist/plan-milestones@2`、`codist/impact@1`、`codist/placeholder@1`；旧版 `arch@2` / `plan-milestones@1` / `drawing@6` 的只读兼容边界。
3. **码表**：每个新码 → 触发条件 → 可执行 fix 文本 → 锁住它的测试；码必须进对应闭集（`drawing_codes.py` / `codes.py` / `flow_model.BLOCKED_CODES`，按归属）。
4. **门与顺序**：四个阻塞点（里程碑确认、图纸注册/升版、派工请求、里程碑收口）各自先判什么、后判什么、fail-closed 怎么落。
5. **生效点与 stale**（见 §3 督导口径）。
6. **四条解除通道**与独立任务豁免的记录形状。
7. **记录存放**：影响面记录目录/命名/排序；最新一条生效的判据（不许靠文件系统顺序）；占位与历史债务清单路径。
8. **测试矩阵**：3 档 × 4 通道 × 4 制品类型，每格正/反例；另加回滚、占位、层声明、签字、生效点前后。
9. **文件清单与事件预算**：预计改哪些文件；真实仓库预计 **+2 事件**（`arch.registered` rev4、`milestones.confirmed` rev10），不得超。
10. **自举**：`(PRD rev19, ARCH rev4)` 这一对用“记录先行”（`bootstrap: true`，不参与阻塞）；生效点从下一对起。

### B. 契约实现（代码 + 测试）

版本与语义以 REQ-91…101 / AC-110…125 为准；PRD 与讨论记录冲突时以 **PRD 为准**，并在 design.md 记差异。

1. **`arch@3`**（`arch_schema.py` / `arch_model.py` / `arch_layers.py` / `arch_register.py` / `arch.py`）：
   - `confirmation`：`{by: operator|supervisor, at, capability_ref?, reason?}`；`operator` 可不填 `capability_ref`，`supervisor` 代签**必须**有 `capability_ref` 与非空 `reason`；未签字/签字人非法/代签无来源 → 拒。**`confirmation` 不进 `arch_hash`**（改签字不改内容）。
   - `technology`：11 个设计点，每项 `{decision, reason}` 或 `{na: true, reason}`；缺项/缺理由拒。11 项：语言运行时、框架与库、开源复用、前后端与 API 边界、数据存储、部署拓扑、可扩展/插件点、并发模型、安全边界、可观测性、配置方式。
   - `build_buy`：每个自造/复用决策一行，必填 `need, options[], chosen, license, maintenance, exit_cost, rejected_reason`；缺任一必填拒。
   - `layers`：对象数组 `{id, definition, depends_on[], rejects[]}`（至少领域层与交付层；新增层要有 `rejects` 反例说明）；模块的 `layer` 必须落在**声明集合**里；检查器不再读 `arch_model.LAYERS` 常量（codist 自身仍声明 6 层）。`@2` 的旧 `layers[].id` 只读兼容。
   - `rollback_of`：可选正整数，指向被回滚 revision；回滚是**新 revision**、同样要签字/影响面/理由；不新增事件类型；`rollback_of` 进内容 hash（它是内容的一部分）。
   - **内容快照（G-1）**：`arch register` 必须把**完整正文**写成 `arch/<arch_id>.rev<revision>.md` 快照，`arch.registered` payload 增加 `snapshot{path, sha256}`（sha256 对整份快照文本）；`arch rebuild` 必须能只凭账本事件 + 快照重建 `arch/REGISTRY.json` 投影，快照缺失/哈希不符 → 拒（不猜）；重建不删除有事件引用的快照。
   - `arch check` 的 `prd` pin 仍必须最新；rev4 钉 PRD rev19。
2. **`plan-milestones@2`**（`milestones.py` / `plan_model.py` / `plan_render.py`）：
   - 新增 `arch{id, rev, hash}` 与 `scale_hint`；`scale_hint` 支持 `{mode: percent, percent, base: req_ac_count, derived_count, rationale}` 或 `{mode: target_count, target, derived_count, rationale}` 或 `{mode: na, rationale}`；X% 只用于**推导个数**，不是每个里程碑的硬指标。
   - `milestones confirm` 门：计划引用的 ARCH 已注册、已签字、pin 内容 hash 最新、当前无未解除 hold；缺一拒。确认写 `docs/plan.milestones.json`（`@2`）+ `milestones.confirmed` 事件（payload 含 `arch` 与 `scale_hint` 摘要）。
   - `milestones check` 读 `@2`；`@1` 只读兼容。
3. **`impact@1`**（新模块，建议 `arch_impact.py` + CLI `codist.impact`）：
   - 记录绑定 `(prd_rev, arch_rev)`；字段 `level(none|minor|major)`、`affected{components[],modules[],milestones[],drawings[]}`、`evidence{diff_sha256, summary}`、`rationale`、`decided_by`、`capability_ref`、`at`、`revision`（同一对内的记录序号）、`bootstrap`（可选 bool）。
   - **最新一条生效、不叠加**：同一对取 `revision` 最大者；重复 `revision` 拒。
   - **缺记录按 major**（fail-closed）；非法等级拒。
   - 机器候选集：对两版 ARCH 内容做确定性 diff（模块增删、换层、组件变化、驱动/选型变化），并算“被删/换层模块被哪些已注册图引用”；人只能**加宽** `affected`（记录必须是候选集的超集），不能删；`evidence.diff_sha256` 必须等于重算值，篡改即拒。
   - 只读状态命令：输出当前 `(prd, arch)` 对、等级、受影响集合、已走通道、是否 hold。
4. **四个阻塞点**（REQ-98）：
   - 里程碑确认、图纸注册/升版、派工请求、里程碑收口。
   - `none` 不阻塞；`minor` 只阻塞受影响集合；`major` 阻塞全部，**已完工图纸**（有 `drawing.closed` 且其后无 `drawing.reopened`）豁免、重开后恢复阻塞。
   - 四条通道：①新 PRD+新 ARCH 均注册且该对判定非 major；②PRD 回滚（新 revision + `revert_of`）；③再升版后判定非 major；④operator 授权独立任务（记录 scope/到期，只放行该任务，**不清除**全局 hold）。
   - 受影响的已完工图纸记一条可枚举复验债务（owner/到期）。
5. **`placeholder@1`**（新模块，建议 `review_placeholder.py` + 债务清单）：
   - `reviews/<制品>.<rev>.placeholder.json`：`{schema, artifact{kind,id,rev,hash}, reason, target_milestone, prompt, created_by, at}`。
   - 注册门 helper：PRD/ARCH/里程碑/图纸注册时，**占位或评审记录二者之一**必须存在；都缺拒。只判存在与形状，不判质量。
   - 占位提示词固定模板，CLI 打到 stdout 返回当前会话；工具写一条 note（`kind=review`，`affects_current=true`）。**不新增 DSH 发送、不新开 DSH 会话**。
   - 历史评审债务：`reviews/REVIEW-DEBT.json`（可枚举条数/owner/到期；至少含 12 张图 + ARCH rev3 + PRD rev19 的占位/未评审项）。验收 `tests.test_review_debt`。
6. **`drawing_arch_pin.py`**：stale 改为按**内容 hash + 生效点**（见 §3），成员检查改读 ARCH 声明的层集合；`@6` 旧图不得因 ARCH rev4 变红。
7. **`#39` 的本轮部分**：每个**新门**至少一条变异测试（抽掉判据函数后该码必须消失）；AC 的 verify 命令必须指向真实测试模块。完整的“machine run 必须断言内容”通用判据留 A3，不在本轮改 `drawing_task.py` 的既有语义（避免 12 图返工），但 design.md 要写清交接。
8. **`note.py`**：`KINDS` 加 `review`；相关闭集测试同步。
9. **`ledger_core.validate_payload`**：补 `arch.registered`（含 `snapshot`）与 `milestones.confirmed`（含 `arch`）的形状校验；旧事件只读兼容。
10. **事件闭集**：不新增事件类型；回滚复用 `arch.registered`。

### C. ARCH rev4 候选（未注册）

`dispatch/M4/A2/ARCH-0001.rev4.md`：

- `schema: codist/arch@3`、`revision: 4`、`prd` 钉 PRD rev19（hash 见上）。
- 模块/组件：在 rev3 基础上**只增不删不改名**，确保 6 张 `@6` 旧图的模块/层集合仍是子集；为 `review` 组件补占位与债务模块（如 `review_placeholder`、`review_debt`）、为 `spec-arch` 补 `arch_impact`/`arch_snapshot`（或等价）、把新门归属写清。
- `layers` 升为对象数组（6 层，含定义、依赖规则、`rejects` 反例）；`technology` 11 项（codist 是 Python 3.12 + 标准库 + JSONL + 无服务；前后端/数据存储/部署拓扑等不适用项写 `na` + 理由，不要虚构）；`build_buy` 至少覆盖 argparse/unittest/json/JSONL 等真实选择与“不引入第三方依赖”的理由。
- `confirmation`：supervisor 代签，`capability_ref = "operator@2026-11-05T23:52+08:00:authorize-M4.2#arch-rev4"`，`reason` 写明依据（operator 授权 M4.2；内容来自已确认的 reqdiscuss §2–§14）。**督导会核对这条授权**。
- 正文加一段 rev4 变更说明；机器块与正文一致；`arch check` 在临时副本注册后必须 0。

### D. 记录（真实路径，先落文件；注册后才有门读）

- `arch/impacts/PRD-0001.rev19__ARCH-0001.rev4.json`：`bootstrap: true`；等级在 `none`/`minor` 中选一个并写理由（建议 `minor` + `affected.milestones=[M4,M5]`、`affected.drawings=[]`，因为 REQ 重切了 M4/M5；若你判断 `none` 更准确，必须在 design.md 论证）。`decided_by: supervisor`、`capability_ref` 同上、`at` 用当前时间（+08:00）。
- `reviews/ARCH-0001.rev4.placeholder.json`：`target_milestone: M4`、`created_by: supervisor`、固定提示词。
- 校正 `reviews/PRD-0001.rev19.placeholder.json` 到 `placeholder@1` 形状（若字段不符）。
- `reviews/REVIEW-DEBT.json`：可枚举。
- 真实账本仍 170；这些文件不得触发任何现有门变红。

### E. 临时副本演练（必须做，收据进 `dispatch/M4/A2/logs/`）

```text
$tmp = Join-Path $env:TEMP ("m42-" + [guid]::NewGuid())
robocopy . $tmp /E /XD .git __pycache__ /XF *.lock | Out-Null
Copy-Item dispatch/M4/A2/ARCH-0001.rev4.md $tmp/arch/ARCH-0001.md -Force
Copy-Item dispatch/M4/A2/MILESTONES.rev10.draft.md $tmp/docs/MILESTONES.draft.md -Force
Push-Location $tmp; $env:PYTHONPATH = "$tmp\src"
py -3 -m codist.arch check arch/ARCH-0001.md
py -3 -m codist.arch register arch/ARCH-0001.md
py -3 -m codist.milestones confirm docs/MILESTONES.draft.md
# 然后逐条跑：arch check / milestones check / plan --check / 12 图 --stage list /
# prd_revision scan / claims --strict / sources check / sources check --prd /
# ledger verify --full / arch rebuild（删掉投影后重建、缺快照时拒）
Pop-Location
```

验收：上列全 0；`arch.registered` rev4 在**副本**里 +1；6 张旧图仍绿（生效点豁免）；新图钉旧版被 `E_ARCH_STALE` 拒（夹具/单测证明）；真实仓库 `ledger` 仍 170、`git status` 只有你声明的文件。

## 3 督导口径（必须按此实现；要偏离先在 design.md 论证并报 blocked）

1. **pin 的语义**：任何新注册/升版的图，pin 必须指向**已注册**的 ARCH revision，且 hash 等于该 revision 的 `arch_hash`；是否允许“旧 revision”由影响面等级决定（见 2）。
2. **stale 不是版本号驱动**：`E_ARCH_STALE` 只在“pin 的内容 hash ≠ 最新已注册内容 hash **且** 影响面要求本图调整”时触发。`none`：不触发；`minor`：受影响集合触发；`major`：未完工图触发（已完工图豁免，重开恢复）。
3. **已注册图不追溯判红**：`drawing check` 对已注册图按当时事实判；ARCH 升版后旧图不因版本号变红（生效点 = `drawing.validated` seq 早于最新 `arch.registered` seq）。
4. **回滚同内容不 stale**：若旧 pin 的内容 hash 等于最新内容 hash（回滚回同一内容），不报 stale。
5. **缺记录按 major**；记录必须 `bootstrap` 的自举对不参与阻塞（记录先行、工具只校验形状）。
6. **门只判可计算项**：架构好坏、切分粒度、选型是否合理一律不进机器门，进评审占位/后续 M5。
7. **记录排序确定性**：所有集合进记录前排序；影响面“最新”按 `revision` 判，不按文件时间。
8. **时钟可注入**：记录里的 `at` 由参数/时钟注入，便于测试；不要用不可控的 `datetime.now()` 直接写断言。

## 4 交付物清单

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `dispatch/M4/A2/design.md` | §2A 十项齐全；对照表无空项 |
| 2 | 代码 + 16 个测试模块 | AC-110…125 的 verify 测试名逐个存在且 pass；全量 `unittest discover` OK，测试数 ≥1809 |
| 3 | `dispatch/M4/A2/ARCH-0001.rev4.md` | 临时副本 `arch register` 成功；`arch check` 0；旧图 6 张仍 0 |
| 4 | `dispatch/M4/A2/MILESTONES.rev10.draft.md` | `@2` + arch 块 + scale_hint；临时副本 `confirm` 成功、`milestones check`/`plan --check` 0 |
| 5 | 影响面 + 占位 + 债务记录 | 文件在真实路径；形状合法；不改变现有门禁 |
| 6 | `dispatch/M4/A2/logs/*.txt` | 每条门禁命令 + 退出码 + 关键输出 |
| 7 | `dispatch/M4/A2/codex-task.md` / `codex.md`（+ 轮次存档） | codex 到 `P0=0 / P1=0`；逐条处置 |
| 8 | `dispatch/M4/A2/report.md` + `DONE.md` | 督导可逐条复跑 |

16 个测试模块（PRD 已钉死，缺一不可）：
`tests.test_milestone_arch_gate`、`tests.test_arch_selection`、`tests.test_arch_build_buy`、
`tests.test_arch_layers_declared`、`tests.test_arch_confirmation`、`tests.test_arch_rollback`、
`tests.test_arch_snapshot`、`tests.test_arch_impact`、`tests.test_arch_impact_diff`、
`tests.test_arch_impact_gate`、`tests.test_arch_unblock`、`tests.test_milestone_scale`、
`tests.test_review_placeholder`、`tests.test_review_debt`、`tests.test_arch_schema_versions`、
`tests.test_impact_matrix`。

## 5 codex 评审（唯一评审通道）

1. 写 `dispatch/M4/A2/codex-task.md`：**自包含**（本轮范围、契约、你声称的证据、要它重点判的 8–10 条、明确“只读、不得改文件/账本、不能跑测试（临时目录受限）时以代码与收据为准”）。
2. 运行（在仓库根，PowerShell）：
   ```text
   Get-Content dispatch/M4/A2/codex-task.md -Raw -Encoding UTF8 |
     codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A2/codex.md -
   ```
   每轮覆盖 `codex.md`，把该轮存为 `codex-round<N>.md`；配额 403 就停，报 blocked，**不许换模型硬跑**。
3. 判据：`P0=0 / P1=0`；每条 P0/P1 必须修完并复评；P2 逐条记处置（修/记账+owner+到期）。**不得用“声明”代替证据**；codex 指出的每条都要能指到文件/行/命令输出。

## 6 汇报（你 → 督导）

`dispatch/M4/A2/report.md` 至少包含：

- 结论（能交/不能交，一句话）；
- 交付物表（文件、行数、职责）；
- 契约与码表（与 design.md 一致）；
- 16 个 AC 测试的实跑结果（命令 + 退出码 + 测试数）；
- 临时副本演练的命令、退出码、关键输出，特别是 `arch check` 转绿、6 张旧图仍绿、新图旧 pin 被拒；
- **真实账本仍 170** 的证据（行数、`git status --porcelain`）；
- codex 轮次表（P0/P1/P2 + 每条处置）；
- 未完成/风险/给督导的注册步骤（精确命令）；
- 明确写：`未提交 Git、未写真实账本、未改已注册产物`。

`DONE.md`：一页状态 + 数字（测试数、账本数、文件数、codex 轮次、有无 blocked）。

**督导随后会做**：复核 diff → 把候选提升为 `arch/ARCH-0001.md` / `docs/MILESTONES.draft.md` → 真实账本写 `arch.registered` rev4 + `milestones.confirmed` rev10（+2）→ 跑全部门禁与全量测试 → 提交 → 向 operator 汇报。你的报告要让这些步骤能**逐条复跑**，不要只写“已通过”。

## 7 明确不做

- 不做 `review.jsonl`、17 码、p0–p3、`accepted`、评审裁决（M5）。
- 不做自动生成架构/UML/图形化；不做“架构好坏”的机器判定。
- 不做 PRD 原地回滚（只能新 revision + `revert_of`）。
- 不做夹具隔离（A3）、不做 `drawing_task.py` 的通用 `#39` 判据（A3）、不做 B3 四档语义（M5）、不重收口 M1/M2/M3。
- 不新增 DSH 发送能力、不新开 DSH 会话（占位只回当前会话）。
- 不改 `docs/TODO.md`、`docs/HANDOFF_TWO_MACHINES.md`（督导复核后统一同步）。
