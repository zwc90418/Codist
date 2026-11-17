# DRW-0002 M1 契约收尾：声明闭集、属主派生、裁决留痕与注册清单

第二张图，M1 的最后一块契约。DRW-0001 交付的是"账本能读、命令有出口"；本图交付的是**"图纸这个合同本身判得住"**——可声明什么、路径归谁、缺口怎么裁、注册前答哪八问。

它同时收掉 M1 里 DRW-0001 没认领的每一条 REQ：M1 的 32 条里 DRW-0001 覆盖 9 条，剩下 23 条一直没有图。本图的 scope 就是这 23 条，**再加 REQ-01**——它的 AC-02（快照删掉后等价全量回放）此前两张图都没有认领，M1 的 L0 会因此直接红。

本图不改 PRD、不改需求记录、不改 `DRW-0001.md`。除本文件外只新增 `dispatch/DRW-0002/dry-run.md`（签署前的干跑记录）；其余改动都是任务，不是本轮施工。

rev13 处置 rev12 双路评审：codex 的 p1 是“注册事实必须来自账本”，已按此改——不再有“固定对象豁免字符串”，改成**按账本事实判定的门禁**（已注册 = 账本里有同 `(drawing_id, revision)` 且 hash 匹配的 `drawing.validated`；`REGISTRY` 只是索引，冲突报 `E_REGISTRY_MISMATCH`）。另落 9 条 p2：`writes` 的本人例外收紧到 OWNERS 路径（`:365`）、W-11/W-12 改对、重复属主优先级、三份新文档进 OWNERS（33 条）、删掉正文手写 C/X 编号与计数（改由机器块与只读自检脚本保证）、T05 补 X-07、`doctor` 改走离线测试、`@2` 隔离上下文、版本与计数残留。独立干跑记录在 `dispatch/DRW-0002/dry-run.md`，签署在它之后。

rev15 处置 T05–T07 收口后攒下的合同级缺口，只改口径与账，不改需求、不新增任务：**T07 的三条关系判据与干跑记录的机器格式入契约**（入口签名归一化、依赖闭包、模块触达，以及缺口/处置表的解析规则与“不是这一稿”的判法）；**T06 的 `writes` 补上 `docs/PORTABILITY-EXEMPTIONS.json`**（此前每轮重算豁免表都会在自审里留一条授权但声明不到的条目）；**`ceilings` 增加 `ratchet_exceptions`**（`ownership.py` 898 行、`prd_revision.py` 455 行、两份测试，owner=supervisor，到期 rev16——R1 要求例外必须有 owner 与到期日）；**新增 DEC-23…DEC-28**，把 G-29/G-31/G-32/G-33/G-34/G-35/G-37 与 `dispatch/**` 属主口径逐条定死，实现统一归 rev16 的判定器补齐轮。PRD 仍钉 **rev11**：这批判定都是“PRD 已经要求、实现没跟上”（REQ-42 明写每个必填字段必须有 REQ 认领、AC-79 的 verify 已指向 `tests.test_decision_record`），改 PRD 反而会把实现缺口写成需求变更，故 PRD 不动。

rev9 是 rev8 双路评审判“不能派”之后的前滚稿，rev1…rev8 不回滚、不原地改写。相对 rev8 只改十一处，不扩范围：**属主改成 AC-78 rev11 的口径**（写权 = `path_prefix` 且本图 `modules` 声明；`authority_of` 只作引用，不授予写权），移交表补 W-03/W-11/W-12/W-20/W-21 与 EP-01/02/03/06 的链级自检；**删掉对 REQ-58 `resolution_by` 的依赖**（整链随模块一起移交，不留只有 M2 字段能表达的双属主）；**自举豁免在 rev11/rev12 改成注册表门禁**（以账本事件判已注册；重复校验放行；无事件的新首次注册必须 `@2` + 六项）；**`@2` 复验只在隔离副本里做**（不改已登记字节）；**T10 的第一条 C 是真仓库 `plan --write`**、第二条才是 `plan --check`，并写清 `generated` 不是路径写权；**七个目录夹具补尾斜杠**；`writes` 措辞改成“不得认领**别的任务**的路径”并补正反例；**AC-02/AC-61 统一记 manual + `docs/closure/M1.json` 的 `ac_deferred[]`**（本图不创建该文件、不声称已验证）；**T08 补 `sources baseline --write` 收据**；**计数改实测**（OWNERS 33、DEC 28、符号 10、测试 51）；**干净副本 12 条失败单独立 DEC-22**。PRD 钉 **rev11**（`975fdf07…`）。

## 依据

PRD-0001 **rev11**（`975fdf07…`），61 REQ / 80 AC。rev11 只改两处：AC-78 把模块写权收紧成“`path_prefix` **且** 本图在 `modules` 里声明该模块；`authority_of` 符号只作引用”；AC-72 的 L1 增加 AC 级延后（`docs/closure/<里程碑>.json` 的 `ac_deferred[]`：`ac_id`/`owner`/`due_milestone`/`destination`，`due_milestone` 必须晚于当前里程碑，有记录才计入 L0、不计为已验证）。里程碑 M1（32 条 REQ，`docs/plan.milestones.json` 已按 rev11 重新确认（里程碑 rev2））。

scope 内的 24 条 REQ：`REQ-01`、`REQ-02`、`REQ-05`、`REQ-20`…`REQ-28`、`REQ-37`、`REQ-41`…`REQ-46`、`REQ-49`、`REQ-52`、`REQ-53`、`REQ-60`、`REQ-61`；对应 30 条 AC：`AC-02`、`AC-03`、`AC-04`、`AC-08`、`AC-09`、`AC-30`…`AC-39`、`AC-54`、`AC-57`…`AC-62`、`AC-65`、`AC-68`、`AC-69`、`AC-76`、`AC-77`…`AC-80`。

其中 **10 条是 manual AC**：`AC-02`、`AC-33`、`AC-34`、`AC-37`、`AC-54`、`AC-57`、`AC-58`、`AC-59`、`AC-60`、`AC-61`；它们的收据是"机器半 + `dispatch/M1/manual.jsonl` 里的人工判定"，两栏都要有（DEC-16）。0001 的 `AC-05`/`AC-07` 同属 M1 的 manual 面，归 rev24，本图只在 DEC-18/16 里点名。

来源：`reqdiscuss/codist/2026-10-23-closure.md` #04–#13、#20；`dispatch/M1-CLOSE/ruling-rev23.md` ③；`dispatch/DRW-0002/review-rev5-codex.md`、`review-rev5-dsh.md`；本图的增量干跑（`dispatch/DRW-0002/dry-run.md`）。

## rev5 之后两路评审的缺口（rev6 逐条落点）

| 缺口 | 现象 | rev6 的落点 |
|---|---|---|
| 属主规则与 OWNERS 打架（codex p1-1 / DSH p2-6） | `writes` 被写成"不许认领 OWNERS 路径"，T06 的 8 份 docs 全中 | 规则⑤改成"不许认领**别的任务**在 OWNERS 里的路径"；T06 的 `writes` 合法（它就那 8 份的属主） |
| 跨图派生没落地（codex p1-2 / DSH p1-5） | 6 个模块两图各有任务，"等 rev24 让出"不是当前事实 | `owner_of(drawing_id, path)` + 有效属主=最新注册且声明该模块的图；T02 C-08 用两张真图自检（DEC-13） |
| 注册链把后置检查器塞给 T01（DSH p1-3） | T02–T09 只依赖 T01，却要让 T01 的 `drawing.py` 调它们 | `drawing#register_check` + `CHECK_MODULES` 延迟导入；`--require-checks` 在 T10 证明六个全挂上（DEC-14） |
| `@1` 自举没被 `@2` 验过（codex p1-2 连带 / DSH p1-4） | 全图没有一条 C 把本图块当 `@2` 判 | T01 C-04 在隔离副本用 `@2` 跑 full；负例夹具显式 `@2`；旧图 C 改 full（DEC-03） |
| `PROGRESS` 过期（DSH p1-2） | T01/T04/T06 的 discover 阶段就红（当前 446 条 1 失败） | `docs/PROGRESS.md` 进 OWNERS + T01 `writes`；T01 C-01 先 `plan --write`；T04/T06 收窄（DEC-15） |
| T03 的 `+1`（codex p1-3） | 该版本早已注册，复跑不可能 +1 | 复跑 `+0`；首次 `+1` 进隔离夹具（T03 的幂等收据） |
| 接缝负例虚设（codex p1-4） | W-06/W-22 借 `scan`/`scope_drift` 证明注册口 | 两条改成 `drawing check <坏图夹具>` 并断言拒绝码（DEC-14） |
| manual AC 无记录（DSH p1-1） | 10 条 manual 只有 AC-02 有 DEC | T04 `created` `dispatch/M1/manual.jsonl`，12 条待填；映射表加"人工半"列（DEC-16） |
| AC-02 机器半空转（DSH p2-8） | 无 snapshot 实现，造了也没人读 | 机器半改指真实缓存 `ledger/HEAD.json`；snapshot 差异写 DEC-17 |
| 口径不符（codex p2 / DSH p2-9/12） | 盘符 67/28、测试派生 33→23/10、模块 18 与并集 23 | 全部改实测：盘符 21 文件/100 处（排除 `dispatch/**`、`reqdiscuss/**`）、测试 48→31/17、模块 18/并集 23/仓库 33（DEC-04/05/07） |

### rev2 的缺陷（rev3 起已闭环，保留作历史）

| 缺陷 | 现象 | 当时的落点 |
|---|---|---|
| 自举与签署顺序（三路） | `@1` 下用新键注册；干跑记录在签署之后才交付 | DEC-03 + `dispatch/DRW-0002/dry-run.md`（签署前）+ T07 不再交付 dry-run |
| T07 用了 M2 的规则（三路） | `E_ENTRY_OWNER_CROSS` 会让本图 EP-01 自判红 | T07 改回 `E_STEP_USES_LATER_ENTRYPOINT`，REQ-58 留 M2 |
| 跨图属主对账不全（三路） | 实际 4 符号/6 模块/4 入口，DEC-01 只列 3 且错算 `dsh_bridge` | DEC-01 三张全量表 + rev24 让出 EP-07/EP-08、W-20/W-21 |
| 先红步骤进 evidence（三路） | 10 条 `expect_exit:1` 进 `done_when`，L1 复跑必红 | 移出机器块，另立「先红回执」；L1 只复跑 green/负例 |
| AC-02 无人认领（三路） | M1 的 41 条 AC 只覆盖 40 条 | AC-02 与 REQ-01 进 scope 与 T09，口径见 DEC-12 |
| AC-29 门禁没交付（三路） | `milestones propose --prd` 退 2，而 `milestones.py` 归 0001 | AC-29 移交 rev24，事实与到期写进 DEC-11 |
| AC-65 没有干净环境（三路） | 只有谓词收据；`plan --check` 当前还红 | T10 加真实 venv 复跑 + 先 `plan --write`（DEC-06） |
| 码表 48 与 AC-35 冲突（三路） | 图纸擅自把"48 个码"改成"每码有 fix" | PRD rev10 已把规模改成"由代码常量决定"；T01 预登记全部终态码并移文档（DEC-02） |
| 18 模块 > 15（三路） | 新增的 8 个不是存量 | 按 rev10 的 REQ-27 例外路径登记（owner/到期日/capability_ref/为什么不能拆），DEC-07 |
| `scope_drift.py` 超线（两路） | 539 行 > 400，T02 还要往里加 | T02 先拆再加：净增 0，落到 ≤400，新增逻辑进 `ownership.py` |
| 声明机制无合法目标（两路） | `modified` 的唯一示例在 `drawings/**`（forbidden）；OWNERS 只 7 条 | `modified` 换 `AGENTS.md:10`；夹具走 `created` |
| `portability` 必红（claude） | 被跟踪文件里有盘符 | T06 清理文档类、冻结代码/夹具类并登记豁免（DEC-05，数字口径 rev6 重算） |
| wiring 负例虚设（claude） | 14 条只断言"单测退 0"；4 个夹具没交付 | 22 条负例全改成 CLI 反向调用，夹具逐个列进交付物 |
| M1/M2 收口死锁（三路） | `milestone.closed` 在 M2，M2 `after:[M1]` | 收口器引导期例外，只对 DRW-0003、到期=M1 收口（DEC-10） |

## 结构

十八个模块，各自一个文件。**一个模块只能有一个任务**——属主派生先落到模块，再由 `authority_of` 反查任务；同一模块被两个任务声明就是属主冲突。派生的模块集合取**已注册图纸声明过的全部模块**：本图 18 个、0001 的 11 个、去重后并集 **23** 个（仓库 `src/codist/*.py` 实际 33 个文件，未声明的那 10 个只在被改时才需要登记）。18 是"本图声明的数量"，23 是"派生用的并集"，两者不是一回事；REQ-27 的例外按 23 登记（DEC-07）。

| 模块 | 层 | 文件 | 管什么 | 属主 | 行数现状 |
|---|---|---|---|---|---|
| `drawing_schema` | `domain` | `src/codist/drawing_schema.py` | 结构、标识、确认检查、任务 kind 闭集 | T01 | 400（本图净减：版本表移走） |
| `drawing_codes` | `domain` | `src/codist/drawing_codes.py` | 码表闭集与 fix 文案 | T01 | 107 |
| `declarations` | `domain` | `src/codist/declarations.py` | 声明键闭集、版本表、新增键的三件套 | T01 | 新增 |
| `decision` | `domain` | `src/codist/decision.py` | 五段裁决记录的校验、引用与不可变 | T03 | 新增 |
| `checklist` | `domain` | `src/codist/checklist.py` | 注册前八问、字段认领、谓词闭集、manual 记录形状 | T04 | 新增 |
| `drawing_relations` | `domain` | `src/codist/drawing_relations.py` | 步骤入口检查、干跑门禁、baseline 约束 | T07 | 新增 |
| `prd_checks` | `domain` | `src/codist/prd_checks.py` | 术语表、闭集名字、AC 命令可达 | T08 | 271 |
| `ledger_core` | `domain` | `src/codist/ledger_core.py` | 封套 11 字段、类型闭集、快照等价判定 | T09 | 276 |
| `ownership` | `service` | `src/codist/ownership.py` | 属主派生、声明判定、仓库级 `OWNERS` 表 | T02 | 新增 |
| `scope_drift` | `service` | `src/codist/scope_drift.py` | 只留 diff 解析与按序判定 | T02 | 539 → ≤400（先拆再加） |
| `prd_revision` | `service` | `src/codist/prd_revision.py` | PRD 版本绑定、失效求交、里程碑门 | T05 | 新增 |
| `dsh_bridge` | `io` | `src/codist/dsh_bridge.py` | 只新增凭据存在性读取；签名与投递仍归 0001 | T06 | 316 |
| `sources` | `cli` | `src/codist/sources.py` | 锚点核对与锚点基线 | T08 | 160 |
| `drawing` | `cli` | `src/codist/drawing.py` | 注册口：阶段顺序与出口 | T01 | 289 |
| `prd` | `cli` | `src/codist/prd.py` | PRD 校验入口的退出码与 warning 出口 | T08 | 344 |
| `doctor` | `cli` | `src/codist/doctor.py` | 环境与凭据存在性的单一判定点 | T06 | 新增 |
| `portability` | `cli` | `src/codist/portability.py` | 绝对路径/盘符/主机名/凭据扫描与豁免 | T06 | 新增 |
| `ledger` | `cli` | `src/codist/ledger.py` | `verify --schema` / `--payload-limit` | T09 | 51 |

八份新增（`declarations`、`decision`、`checklist`、`drawing_relations`、`ownership`、`prd_revision`、`doctor`、`portability`），十份既有。十八个模块**超出 REQ-27 的 15 个**，按 rev10 的例外路径登记（DEC-07），不在这里洗掉。

## 任务

十二个任务：T01 建注册口与闭集；T02 做属主派生与越界判定；T03 裁决留痕；T04 八问与字段认领；T05 版本绑定与失效求交；T06 `doctor` 与可移植性；T07 关系层与干跑门禁；T08 PRD 侧契约；T09 账本封套与快照等价；T10 收口；T11 把写权移交改成注册产物里的数据；T12 把里程碑负例夹具改指 M6。T02…T09 只依赖 T01；T11 依赖 T01/T02；T12 依赖 T07；T10 依赖其余全部。

### T01 声明闭集、schema 升位与注册口

- 身份：`build`，无依赖，`entry`。REQ-21/22/23/24/25/26/27/45/61；AC-31/32/33/34/35/36/37/61/77。
- 交付物：D-01 `declarations.py`（21 键闭集 + 版本表 + 三件套）；D-02 版本门控（`@1` 只读兼容、不判闭集；新注册必须 `@2`；`@2` 起 `forced` 报 `E_DECL_UNKNOWN`）；D-03 注册口的阶段顺序 + `register_check`/`CHECK_MODULES` 延迟导入 + `--require-checks`；D-04 `docs/DRAWING-CODES.md` 与码表预登记；D-05 三份声明夹具（块内显式 `@2`）与三份收据测试；另外 `docs/PROGRESS.md` 的重生成（`writes`）。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_plan` | 0 |
| C-02 | `{python} -m codist.plan --check` | 0 |
| C-03 | `{python} -m unittest tests.test_declaration_model` | 0 |
| C-04 | `{python} -m unittest tests.test_declaration_at2` | 0 |
| C-05 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-06 | `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 |
| C-07 | `{python} -m unittest tests.test_drawing_codes_have_fix` | 0 |
| C-08 | `{python} -m unittest tests.test_drawing_contract` | 0 |
| C-09 | `{python} -m unittest discover -s tests -t .` | 0 |
| C-10 | `{python} -m unittest tests.test_check_registry` | 0 |
| C-11 | `{python} -m unittest tests.test_registration_idempotent` | 0 |
| C-12 | `{python} -m codist.drawing check --stage list drawings/DRW-0001.md` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-02 退出 2（临时根没把进度表写新）；C-04 通过但副本其实是 `@1`；C-06 把 `@1` 当成未知版本跳过（它是 DRW-0001 的 full 校验）；C-09 出现改动前就通过的用例；C-10 通过但注册表里没有的首次注册也能放行。
- 不做什么：不给 `forced` 留 `@2` 兼容位；不按当前常量判版本；不在注册失败时写 rev 产物；`plan --write` 只写 `docs/PROGRESS.md`（已声明）。

### T02 属主派生与仓库级 OWNERS

- 身份：`build`，依赖 T01。REQ-61；AC-78。
- 交付物：D-01 `ownership.py`（六条有序派生规则 + `owner_of(drawing_id, path)` 的图纸作用域 + 五类声明的形状与目标判定）；D-02 `OWNERS.json`（**33 条**：20 个入口级测试 + 9 份文档 + 3 份新文档 + `docs/PROGRESS.md`；由任何一次 full check 物化，DEC-20）；D-03 `scope_drift` 先拆再加（539 → ≤400，新增逻辑全部进 `ownership.py`，净增 0）；D-04 三份收据测试（含两图自检）；D-05 八份夹具。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_ownership` | 0 |
| C-02 | `{python} -m unittest tests.test_scope_drift_owners` | 0 |
| C-03 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 |
| C-04 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01` | 2 |
| C-05 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt` | 2 |
| C-06 | `{python} -m unittest tests.test_scope_drift` | 0 |
| C-07 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-08 | `{python} -m unittest tests.test_owner_handover` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-03 通过但 `judge` 退化成按文件名放行；C-05 退 2 但首行不是 `E_SCOPE_DECL_INVALID`；`ownership.py` 把 git 当基线来源；C-07 通过但 `OWNERS.json` 没落盘。
- 不做什么：不读工作区 git 状态（基线由 `--baseline` 传入）；不把 `OWNERS` 表做成 per-task 例外；不要求全仓一次性登记。

### T03 裁决留痕

- 身份：`build`，依赖 T01。REQ-61；AC-79。
- 交付物：D-01 `decision.py` 五段记录（gap / options / decision / owner / revisit）与 `DEC-nn` 形状；D-02 不可变与单向状态；D-03 `tests/test_decision_record.py` + 缺段夹具；本图 28 条记录逐条过 check。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_decision_record` | 0 |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-03 | `{python} -m codist.drawing check --stage list drawings/DRW-0002.md` | 0 |
| C-04 | `{python} -m unittest tests.test_declaration_model tests.test_decision_record` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-01 通过但缺 owner 也能过；C-02 通过但记录只是自由文本。
- 不做什么：不把记录写成注释；不允许新记录静默改写旧 `decision` 段。

### T04 字段认领与注册前八问

- 身份：`build`，依赖 T01。REQ-42/49/61；AC-58/65/80。
- 交付物：D-01 `checklist.py` 八问；D-02 字段认领、`intent` 闭集、`prerequisite` 四谓词；D-03 `dispatch/M1/manual.jsonl`（**本图 `created` 的实体文件**：12 条待填——本图 10 条 manual AC + 0001 的 AC-05/07，字段 `ac_id/owner/due/by/at/evidence/status`，`status=open` 即未验证，DEC-16）；D-04 两份夹具与收据测试。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_contract_checklist` | 0 |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-03 | `{python} -m unittest tests.test_drawing_contract` | 0 |
| C-04 | `{python} -m unittest tests.test_contract_checklist tests.test_drawing_contract` | 0 |
| C-05 | `{python} -m codist.plan --check` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-01 通过但八问只判非空；C-03 通过但 `prerequisite` 仍是自由字符串。
- 不做什么：不替督导填 `by`/`at`/`evidence`（那是收口轮的人工判定）；不把八问写成散文。

### T05 版本绑定与失效求交

- 身份：`build`，依赖 T01。REQ-20/37/46；AC-30/54/62（AC-29 移交 rev24，DEC-11）。
- 交付物：D-01 `changed_refs` 与 `stale_drawings`；D-02 里程碑门（含 DRW-0003 引导期例外，DEC-10）；D-03 `-m codist.prd_revision scan`；D-04 四份夹具（`stale/`、`early/`、`unknown/`、`close-bootstrap/`）与收据测试。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_prd_revision` | 0 |
| C-02 | `{python} -m codist.prd_revision scan --root .` | 0 |
| C-03 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale` | 2 |
| C-04 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/early` | 2 |
| C-05 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown` | 2 |
| C-06 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/close-bootstrap` | 0 |
| C-07 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-08 | `{python} -m codist.milestones check` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-02 退出 0 但把旧图判成失效；C-03 退 3（夹具缺输入，不是被拒）；C-04 把 0003 之外的图也豁免；C-06 通过是因为 `early` 也被豁免。
- 不做什么：不要求磁盘上的 PRD 与旧图同一版；不重算历史哈希；不手改 `plan.milestones.json`；不改 PRD 里 AC-30/62 的字面命令（那要 operator）。

### T06 doctor 与可移植性

- 身份：`build`，依赖 T01。REQ-05；AC-08/09。
- 交付物：D-01 `doctor`；D-02 凭据存在性只报 `set`/`unset`；D-03 `portability`（文件集取自被跟踪集合或 `--paths-from`，**排除 `dispatch/**` 与 `reqdiscuss/**`**；豁免表带 reason 与到期日；输出分开报"清理"与"冻结"并打印运行时计数）；D-04 文档清理与 `AGENTS.md:10` 行区间改写；D-05 五份夹具（含 `leaky/` 目录）与两份收据测试。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_doctor` | 0 |
| C-02 | `{python} -m unittest tests.test_portability` | 0 |
| C-03 | `{python} -m unittest tests.test_doctor` | 0 |
| C-04 | `{python} -m codist.portability check --all` | 0 |
| C-05 | `{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky` | 2 |
| C-06 | `{python} -m unittest tests.test_portability tests.test_doctor` | 0 |
| C-07 | `{python} -m codist.doctor --json` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-03 打印了凭据值；C-05 退 2 但没点名行号；C-04 靠豁免把文档类的真问题吃掉。
- 不做什么：不联网、不建会话、不重启 DSH；不在 `doctor` 里写状态文件；不复制 `dsh_bridge` 的解析；不删 `.tmp-secret.txt`（DEC-05：那是 operator 的动作）。

### T07 关系层与干跑门禁

- 身份：`build`，依赖 T01。REQ-43/44；AC-59/60。
- 交付物：D-01 `drawing_relations.py` 三条判定（`E_STEP_USES_LATER_ENTRYPOINT` / `E_ENTRY_CREATED_TWICE` / `E_MODULE_UNREACHABLE`，**不实现 REQ-58**）；D-02 干跑门禁；D-03 `baseline` 任务的额外约束；D-04 五份夹具（含 `baseline-without-mustnot.md` 与 `baseline-with-mustnot.md`）与收据测试。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_drawing_relations` | 0 |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-03 | `{python} -m codist.drawing check tests/fixtures/relations/step-uses-later-entrypoint.md` | 2 |
| C-04 | `{python} -m codist.drawing check tests/fixtures/relations/baseline-without-mustnot.md` | 2 |
| C-05 | `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` | 2 |
| C-06 | `{python} -m unittest tests.test_drawing_contract` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-03/C-04/C-05 首行不是对应码；C-02 退出 2：本图被自己实现的规则判红；C-06 通过但 kind 闭集里没有 baseline。
- 不做什么：不实现 REQ-58 的双属主/穿越规则（M2）；不改 `created_by` 语义；不交付 `dispatch/DRW-0002/dry-run.md`。

#### T07-R15 判定口径（rev15 钉死，取代任务书里散落的约定）

**入口签名**：先去掉 `{python}` 与 `-m`、把 `[ ... ]` 可选段整段删掉，取「模块名 + 其后第一个非选项 token」。步骤命中入口 = `steps[].run.cmd` 的签名与入口 `invoke` 的签名相等（flag 不参与，所以 `--write`/`--check` 视为同一入口）。

**依赖闭包** = 自身 + `depends_on` 传递闭包 + `prerequisite` 里 `task_accepted(T<n>)` 的传递闭包。

**模块触达** = 该模块 id 出现在某条 wiring 的 `from`/`to` 的 `module#attr` 左半；**按 `path_prefix` 归并**——同一 `path_prefix` 的多个模块 id 视为同一触达单元（已知 false-negative：同前缀的两个模块只接线一个不会报）。

**干跑记录的机器格式**：缺口 = 标题含「缺口」或 `gap` 的段落里、以「数字 + `.` 或 `、` + 空白 + 非空白」开头的行（编号取该数字）；处置 = Markdown 表格（表头有一格含「处置」或等于 `disposition`）里首格为缺口编号的行，处置列为空或含 `未处置` / `待定` / `TODO` / `open` 即未处置。编号在同一段落里重复 → `E_DRY_RUN_OPEN`（无法判定逐条处置）；同一编号多行处置（含多张处置表）**全体汇总后从严**；稿次必须是独立 token（`rev1` 不命中 `rev10`）或 `drawing_hash` 前 8 位。

**干跑门禁的适用面**：只在 `<root>/drawings/<drawing_id>.md` 存在、且从该文件解析出的 `drawing_hash` 与本块相同时判——夹具图、临时 root 与隔离块整段跳过（否则测试夹具必须伪造 dry-run 记录）。

**baseline 约束**：`must_not` 必须含「不得改实现」（`E_BASELINE_MUST_NOT`）、交付物不许 `kind: "command"`；该约束对 `@1` 与 `@2` **都判**，没有旧图例外（REQ-45 没开口子）。

### T08 PRD 侧契约

- 身份：`build`，依赖 T01。REQ-28/41/52/53/60；AC-38/39/57/68/69/76。
- 交付物：D-01 术语表；D-02 闭集名字与规模（只报不拒）；D-03 AC 命令可达（只报不拒；本图新增的 **6 条** AC 测试落地后，M1 范围内不可达只剩 rev24 的 AC-29 与 AC-05 的命令面，DEC-11/18）；D-04 锚点基线（`docs/anchors.baseline.json`：默认加载、缺失硬拒、只能由 `sources baseline` 重写）；D-05 两份夹具与三份收据测试。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_anchor_baseline` | 0 |
| C-02 | `{python} -m codist.sources baseline --write` | 0 |
| C-03 | `{python} -m codist.sources check --prd prd/PRD-0001.md` | 0 |
| C-04 | `{python} -m unittest tests.test_prd_checks` | 0 |
| C-05 | `{python} -m unittest tests.test_sources` | 0 |
| C-06 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 |
| C-07 | `{python} -m codist.sources check` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-06 退出 2（把 warning 变成拒绝）；C-03 通过但基线文件不在仓库里；C-01 通过但 `retired[]` 只判了 id。
- 不做什么：不改 `prd/PRD-0001.md`；不删锚点；不改 `reqdiscuss/**`。

### T09 账本封套与缓存等价

- 身份：`build`，依赖 T01。REQ-01/02；AC-02/03/04。
- 交付物：D-01 `ledger_core#envelope_report`；D-02 `verify --schema` / `--payload-limit`；D-03 **缓存等价**：删掉或改坏真实缓存 `ledger/HEAD.json` 后，读面结果与全量回放逐字相同、不追加 `system.recovered`（AC-02 的机器半改指 HEAD，因为 `ledger/snapshot.json` 在当前实现里不存在，DEC-17）；D-04 两份夹具与两份收据测试（`tests/test_ledger_head.py`）。
- 步骤：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_ledger_schema` | 0 |
| C-02 | `{python} -m codist.ledger verify --schema` | 0 |
| C-03 | `{python} -m codist.ledger verify --payload-limit` | 0 |
| C-04 | `{python} -m unittest tests.test_ledger_head` | 0 |
| C-05 | `{python} -m codist.ledger verify --full` | 0 |

- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：C-02 读 HEAD 缓存代替全量段；C-04 靠"HEAD 本来就在"蒙过（必须显式删/改再读）；C-05 变成写事件。
- 不做什么：不实现快照；不改封套语义与 31 类闭集；不在校验路径重建。

### T10 收口

- 身份：`integration`，依赖 T01…T12。REQ-02/05/37/49/61；AC-03/54/65/77/78/79/80。
- 交付物：D-01 `tests/test_contract_e2e.py`；D-02 `dispatch/DRW-0002/receipt.md`（C → 命令 → 退出码，`created`）；D-03 `tests/test_install_clean_env.py`（真实仓库跑字面 `plan --check`；另一段在临时副本里建 venv、`pip install -e . --no-build-isolation`、清空 `PYTHONPATH`、先 `plan --write` 再 `plan --check`）。
- 步骤（C-01 是收口第一条：`tests.test_plan` 在临时根覆盖进度表生成与过期判定，不写真仓库；C-02 `plan --check` 必须在 T10 被接受之前绿）：

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_plan` | 0 |
| C-02 | `{python} -m codist.plan --check` | 0 |
| C-03 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-04 | `{python} -m codist.prd_revision scan --root .` | 0 |
| C-05 | `{python} -m unittest tests.test_doctor` | 0 |
| C-06 | `{python} -m codist.portability check --all` | 0 |
| C-07 | `{python} -m codist.sources check --prd prd/PRD-0001.md` | 0 |
| C-08 | `{python} -m codist.ledger verify --schema` | 0 |
| C-09 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 |
| C-10 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 |
| C-11 | `{python} -m codist.drawing check --require-checks drawings/DRW-0002.md` | 0 |
| C-12 | `{python} -m unittest tests.test_contract_e2e` | 0 |
| C-13 | `{python} -m unittest tests.test_declaration_model tests.test_declaration_at2 tests.test_ownership tests.test_decision_record tests.test_contract_checklist` | 0 |
| C-14 | `{python} -m unittest tests.test_prd_revision tests.test_drawing_relations tests.test_doctor tests.test_portability` | 0 |
| C-15 | `{python} -m unittest tests.test_ledger_schema tests.test_ledger_head tests.test_prd_checks tests.test_sources tests.test_anchor_baseline` | 0 |
| C-16 | `{python} -m unittest -v tests.test_install_clean_env`（外层断言 skipped 缺席） | 0 |
| C-17 | `{python} -m unittest discover -s tests -t .` | 0 |
| C-18 | `{python} -m codist.doctor --json` | 0 |
| C-19 | `{python} -m codist.milestones check` | 0 |
- done_when：evidence 以机器块 `done_when.evidence` 为准（本任务全部 C）；fail：只跑入口没跑单元收据；C-01 靠首次注册写事件凑绿；C-16 仍然设了 `PYTHONPATH`，或只在副本里自证、没验真仓库的 `plan --check`。
- 不做什么：不放宽任何校验；不把干净环境复跑推给"验收轮"；不在收口里改别人的文件；不在副本里写 `docs/PROGRESS.md` 冒充真仓库进度。

## 先红回执（不进 L1）

rev2 把 10 条 `intent:red` 的 C-01 放进了 `done_when.evidence`，实现后同一命令退 0，AC-72 的 L1 复跑必红。rev3 起把它们**移出机器块**：下面这 10 条只作施工记录，任何一条都不在 `done_when.evidence` 里，L1 不复跑。

| 任务 | 先红命令 | 期望 | 红的原因（必须匹配） |
|---|---|---|---|
| T01 | `{python} -m unittest tests.test_declaration_model` | 1 | `codist.declarations` 还不存在、`@2` 还不被认 |
| T02 | `{python} -m unittest tests.test_ownership` | 1 | `codist.ownership` 还不存在、`forced` 仍能放行 |
| T03 | `{python} -m unittest tests.test_decision_record` | 1 | `codist.decision` 还不存在 |
| T04 | `{python} -m unittest tests.test_contract_checklist` | 1 | `codist.checklist` 还不存在、`prerequisite` 仍是自由字符串 |
| T05 | `{python} -m unittest tests.test_prd_revision` | 1 | `codist.prd_revision` 还不存在 |
| T06（doctor） | `{python} -m unittest tests.test_doctor` | 1 | `codist.doctor` 还不存在 |
| T06（portability） | `{python} -m unittest tests.test_portability` | 1 | `codist.portability` 还不存在 |
| T07 | `{python} -m unittest tests.test_drawing_relations` | 1 | `codist.drawing_relations` 还不存在 |
| T08 | `{python} -m unittest tests.test_anchor_baseline` | 1 | 基线判定还不存在 |
| T09 | `{python} -m unittest tests.test_ledger_schema` | 1 | `verify` 还没有 `--schema` 子模式 |

## M1 未覆盖 REQ 的映射

`docs/plan.milestones.json` 的 M1 有 32 条，DRW-0001 的 `scope.req_refs` 覆盖 9 条（`REQ-01/03/04/47/48/50/51/54/55`，另有一条 `REQ-06` 不在 M1 划分里）。差集恰好 23 条；本图额外认领 `REQ-01`（补 AC-02），共 24 条。

| REQ | AC | 任务 | 收据 |
|---|---|---|---|
| REQ-01 | AC-02 | T09 | `tests.test_ledger_head`（机器半）+ `dispatch/M1/manual.jsonl`（人工半） |
| REQ-02 | AC-03、AC-04 | T09 | `tests.test_ledger_schema` |
| REQ-05 | AC-08、AC-09 | T06 | `tests.test_doctor`、`tests.test_portability` |
| REQ-20 | AC-30（AC-29 移交 rev24） | T05 | `tests.test_prd_revision`；DEC-11 |
| REQ-21 | AC-31 | T01 | `tests.test_drawing_contract` |
| REQ-22 | AC-32 | T01 | full check + `tests.test_drawing_contract` |
| REQ-23 | AC-33 | T01 | `tests.test_drawing_contract` |
| REQ-24 | AC-34 | T01 | `tests.test_drawing_contract` |
| REQ-25 | AC-35 | T01 | `tests.test_drawing_codes_have_fix` |
| REQ-26 | AC-36 | T01 | `tests.test_drawing_contract` |
| REQ-27 | AC-37 | T01 | `tests.test_drawing_contract` + DEC-07 |
| REQ-28 | AC-38、AC-39 | T08 | `tests.test_sources` |
| REQ-37 | AC-54 | T05 | `tests.test_prd_revision` |
| REQ-41 | AC-57 | T08 | `tests.test_prd_checks` |
| REQ-42 | AC-58 | T04 | `tests.test_contract_checklist` |
| REQ-43 | AC-59 | T07 | `tests.test_drawing_relations` |
| REQ-44 | AC-60 | T07 | `dispatch/DRW-0002/dry-run.md` + `tests.test_drawing_relations` |
| REQ-45 | AC-61 | T01 | `tests.test_drawing_contract` |
| REQ-46 | AC-62 | T05 | `tests.test_prd_revision` + DEC-10 |
| REQ-49 | AC-65 | T04 / T10 | `tests.test_contract_checklist` + `tests.test_install_clean_env`（DEC-06） |
| REQ-52 | AC-68 | T08 | `tests.test_prd_checks` |
| REQ-53 | AC-69 | T08 | `tests.test_prd_checks` |
| REQ-60 | AC-76 | T08 | `tests.test_anchor_baseline` |
| REQ-61 | AC-77…AC-80 | T01、T02、T03、T04 | 四条 verify 命令各自一条 |

核对方式：M1 的 32 条减去 DRW-0001 的 9 条得 23 条，加 REQ-01 得 24 条；与全图 `tasks[].traces.req_refs` 的并集比对，**未认领集合为空**。`AC-29` 不在本图 scope（移交 rev24，DEC-11）。

### 10 条 manual AC 的两栏收据

AC-72 的 L1 要求"每条 manual AC 必须有人工判定记录（谁、何时、依据链接），没有记录即未验证"。本图 scope 里的 10 条 manual AC 都要两栏齐全；`dispatch/M1/manual.jsonl` 由 T04 `created`，12 条记录（另 2 条是 0001 的 AC-05/07，归 rev24）如下：

| AC | 机器半（本图交付） | 人工半（`manual.jsonl` 待填） |
|---|---|---|
| AC-02 | `tests.test_ledger_head`：删/改坏 `ledger/HEAD.json` 后读面与全量回放一致、不追加事件 | `by`/`at`/`evidence` 由督导在 M1 收口轮填（tick 部分要等 M5 的 supervisor，DEC-12/17） |
| AC-33 | `tests.test_drawing_contract`：缺 deliverables 报 `E_FIELD_MISSING` 且不写产物 | 同上；依据链接指向该测试的失败输出 |
| AC-34 | `tests.test_drawing_contract`：结构错短路、不写产物 | 同上 |
| AC-37 | `tests.test_drawing_contract`：supervisor 缺 `capability_ref` 被拒 | 同上；本图自己的确认就是一条实例 |
| AC-54 | `tests.test_prd_revision`：旧图钉旧版通过、新 revision 钉旧版被拒 | 同上 |
| AC-57 | `tests.test_prd_checks`：术语缺席被拒并点名 | 同上 |
| AC-58 | `tests.test_contract_checklist`：三个反例各自被拒 | 同上 |
| AC-59 | `tests.test_drawing_relations` + `drawing check` 夹具 | 同上 |
| AC-60 | `dispatch/DRW-0002/dry-run.md` + `tests.test_drawing_relations` | 同上 |
| AC-61 | `tests.test_drawing_contract`（kind 闭集）+ `baseline-with-mustnot.md` 放行 | 同上；状态链（completed→reviewing→accepted）在 M3 才可跑，本图只交静态两半 |

## 接线

| 入口 | 调用链 | 正向 | 反向 |
|---|---|---|---|
| `EP-01` `drawing check` | `drawing#main` → `declarations#check` / `drawing_schema#check_structure` / `checklist#check` / `decision#check` / `drawing_relations#check_relations` / `prd_revision#check_milestone` / `ownership#owner_of` | 退出 0 | 未登记键、缺八问、记录缺段、步骤用后置入口各带码 |
| `EP-02` `prd_revision scan` | `prd_revision#main` → `prd_revision#stale_drawings` | 退出 0 | 有失效图退出 2 |
| `EP-03` `doctor` | `doctor#main` → `dsh_bridge#credential_state` | 退出 0，凭据只报 `set`/`unset` | 缺项退出 2 |
| `EP-04` `portability check` | `portability#check` | 退出 0 | 命中盘符/绝对路径/凭据退出 2 |
| `EP-05` `sources check` | `sources#check_baseline` | 退出 0 | 锚点缺失/降级退出 2 |
| `EP-06` `ledger verify --schema` | `ledger#main` → `ledger_core#envelope_report` | 退出 0 | 封套坏/超限退出 2 |
| `EP-07` `scope_drift check` | `scope_drift#check` → `ownership#owner_of` | 退出 0 | 有主路径被 `writes` 认领、属主派生失败退出 2 |
| `EP-08` `prd check` | `prd#main` → `prd_checks#check_glossary` | 退出 0（warning 不拒） | 术语未定义退出 2 |

## 声明模型（REQ-61 的四条机制）

**闭集**：`declarations` 的键是 21 键闭集——`authority_of`、`import_only`、`writes`、`created`、`materialized`、`generated`、`modified`、`owners`、`decisions`、`decision_refs`、`checklist`、`idempotency`、`concurrency`、`time`、`config`、`states`、`new_types`、`determinism`、`retire`、`contracts`、`error_taxonomy`。`forced` **不在表里**，在 `@2` 图里出现就是 `E_DECL_UNKNOWN`。新增一个键必须同时交出三件：一条 REQ/AC、一条可复跑收据、一次 schema 版本升位；缺一件报 `E_DECL_NOT_REGISTERED`。

**属主派生**（按序判一次，命中即止）：

| # | 规则 | 说明 |
|---|---|---|
| ① | 模块写权 | 路径等于某模块 `path_prefix`，**且本图在 `modules` 里声明该模块** → 写权归引用它的那个任务；`authority_of` 只是**引用清单**，不授予写权（AC-78 rev11）。跨图按序判：**先按显式移交表**（DEC-01）→ 本图模块声明；**没有移交条目且两图都声明同一模块**才报 `E_OWNER_DUPLICATE`，**都不声明**落规则⑥ `E_OWNER_UNKNOWN`（DEC-13） |
| ② | 模块测试 | `tests/test_<模块>.py`、`tests/test_<模块>_*.py` → 该模块属主，`<模块>` 取最长前缀（模块集合取已注册图纸并集，23 个） |
| ③ | 仓库级 `OWNERS` | 入口级测试与文档一文件一属主、`reason` 必填；只判被改路径；属主本人可以 `writes`/`modified`，但**仅限表里的路径**（`src/**` 按规则①的 `path_prefix`、模块测试按规则②派生） |
| ④ | 校验器产物 | `OWNERS.json`、`drawings/**`、`ledger/**`、`docs/plan.milestones.json` 没有任务属主：`OWNERS.json` 由任何一次 full check 物化（DEC-20），其余由注册动作写；任务声明它们报 `E_SCOPE_DECL_INVALID` |
| ⑤ | 任务产物 | 新夹具/新文档走 `created`（基线里不存在才有效；**目录条目以 `/` 结尾，覆盖其下全部文件，相似前缀不算**），既有文档整份改走 `writes`、改行区间走 `modified`、只许命令重生成走 `generated`；`generated` **不是路径写权**（属主不变，任何任务可用命令重生成）；别人的路径报 `E_SCOPE_DECL_INVALID`，属主本人只对 **OWNERS 表里的路径**可以 `writes`/`modified`（DEC-15） |
| ⑥ | 未命中 | `E_OWNER_UNKNOWN`，点名路径 |

`writes` 不许认领**别的任务**的有主路径；**属主本人**也只对 **OWNERS 表里的路径**可以 `writes`/`modified`——`src/**`、`tests/test_<模块>*.py`、模块 `path_prefix` 无论谁都不能用 `writes` 认领，必须按模块声明派生（AC-78）。`created` 只在**传入的基线**里不存在时才有效——基线是 `--baseline` 给的一份路径表，`scope_drift` 自己不跑 git。`modified` 必须写目标行区间或字段，例如本图 T06 的 `AGENTS.md` 第 10 行——**目标必须在非禁区**（`drawings/**` 是 forbidden，永远不能作为 `modified` 的目标，rev2 的例子错了）。`modified` 覆盖纯删除：删除行落在区间外一样报。

**裁决留痕**：任何未被声明覆盖的路径、字段或判定，施工方只能 `propose`；督导的裁决落成五段记录（gap / options / decision / owner / revisit），随该轮入库。评审只能引用或反驳，不得重开同一缺口：记录 id 不可复用，`decision` 段不可改写，重开报 `E_DECISION_REOPENED`。

**注册前清单**：按 R1–R22 回答固定八问，每问的答案必须指到一条 REQ/AC 或一条决策记录。本图的答案：

| 问 | 答案 | 指向 |
|---|---|---|
| 属主 | 十八个模块各一个任务；入口级测试与文档进 `OWNERS`（33 条） | REQ-61 / AC-78 / DEC-01 |
| 错误码 | 终态码表随实现一次登记，每个带 fix | AC-77 / AC-79 / AC-80 / DEC-02 |
| 顺序 | 派生 ①→②→③→④→⑤；注册阶段"结构 → 闭集 → 记录 → 八问 → 关系 → 语义" | AC-78 / DEC-01 |
| 幂等 | 注册幂等键 `(drawing_id, revision)` + `drawing_hash`；重复校验不追加事件 | REQ-61 / AC-78 / DEC-03 |
| 锁 | 注册在账本写锁内判完再落盘；四个写入口的 busy 出口沿用 `E_LEDGER_BUSY` | AC-77 / DEC-01 |
| 配置 | 只有 `DSH_HOME` 与 `PYTHONPATH` 两项进判定；凭据只报 `set`/`unset` | AC-08 / DEC-09 |
| 确定性 | `OWNERS.json` 物化产物按路径排序（声明数组的顺序不参与判定）；findings 按 (path, line, code) 排序；判定只吃 diff 文本、基线、图纸与文件集 | AC-78 / AC-80 |
| 证据 | 每条 C 一条可复跑命令；先红步骤不进 evidence | AC-77…AC-80 / DEC-06 |

## 裁决记录

二十二条，机器落点在 T03 的 `declarations.decisions`。摘要：

| ID | 缺口 | 决定 | owner | revisit |
|---|---|---|---|---|
| DEC-01 | 跨图属主：4 符号/6 模块/4 入口重叠；rev8 的 D-01 仍写“或 authority_of 符号” | 按 AC-78 rev11：写权只认 `path_prefix` + 本图 `modules` 声明；0001 rev24 的 6 符号**只留在它的 `authority_of` 里作 wiring 引用**、删 6 个模块声明（这是 rev24 的动作，本图不改别人的图）；整链随模块移交，不需要 resolution_by | supervisor | rev24 注册时逐项核对 |
| DEC-02 | 码表规模写死；码表收据读 `reqdiscuss/**` | rev10/rev11 已改由代码常量决定；本图预登记终态码，文档在 `docs/DRAWING-CODES.md` | supervisor | 终态码表登记后由 T01 收据锁死 |
| DEC-03 | 自举：本图在 `@1` 下用新键，`@2` 未验过本图；此前的“固定对象豁免”在 rev11 被证伪 | 版本门控 + **隔离副本**复验；门禁按**注册表**：@2 与六项检查只对 `(drawing_id, revision)` 尚未登记的首次注册成立；rev1…rev14（含本稿）都已登记（账本事实，不是豁免）。顺序是 rev14 先注册、T01 后交付门禁；若颠倒，rev14 会被判成未登记的新首次注册、按 `@1` 块被拒 | supervisor | rev24 注册时确认新块是 `@2` |
| DEC-04 | `OWNERS` 覆盖范围与数字口径 | 实测 51 个测试模块（33 既有 + 18 新增）→ 31 派生 / 20 进表；+9 份文档 + 3 份新文档 + `docs/PROGRESS.md` = 表 **33** 条；夹具走 `created`；数字由测试从集合派生 | supervisor | M2 首图注册时复核（到期 2026-11-06） |
| DEC-05 | 盘符让 `portability` 必红；`.tmp-secret.txt` 已删（`fb5b8eb`） | 数字由收据运行时重算打印；`dispatch/**`、`reqdiscuss/**` 排除；文档清理、代码/夹具冻结（到期 2026-11-06）；轮换仍待 operator 收据 | operator | 轮换收据后追加 done（到期 2026-11-06） |
| DEC-06 | AC-65 只看谓词，等于换判据 | T10 C-16：真仓库字面 `plan --check` + **仓库外**临时副本 venv/清空 `PYTHONPATH`/先 write 再 check/核对导入来自安装副本 | supervisor | T10 验收轮（到期 2026-11-06） |
| DEC-07 | 18 模块 > 15；并集 23、仓库 33 | rev10 例外路径：owner=supervisor、到期 2026-11-06、capability_ref、理由；例外按并集 23 登记 | supervisor | 2026-11-06（到期日） |
| DEC-08 | 干跑门禁的对象与顺序 | 干跑先于签署、对象必须是本次签署的那一稿（本块 revision）；门禁只对新 revision 首次注册判 | supervisor | rev24 注册时 |
| DEC-09 | REQ-59/AC-75 属 M2 | 整条移出；三态探测归 DRW-0003 | supervisor | DRW-0003 起草时 |
| DEC-10 | M1/M2 收口死锁 | 收口器引导期：0003 的 `NOT_READY` 不判，`close-bootstrap` 夹具实测放行；豁免只对一张 | supervisor | M1 收口时 |
| DEC-11 | AC-29 的 `propose --prd` 退 2，归 0001 | 移交 rev24，必须写进它的 scope/traces/任务并修 `--prd`；rev24 重钉 **rev11** | supervisor | rev24 注册时 |
| DEC-12 | AC-02 是 manual，判据依赖 M5 的督导 | 机器半由 T09 交缓存等价；AC-02 本体由**督导在收口时**写进 `docs/closure/M1.json` 的 `ac_deferred[]`（due_milestone=M5、destination=M5 落点）；本图任何任务都不创建该文件、不声称已验证；`manual.jsonl` 保持 open | supervisor | M1 收口轮 |
| DEC-13 | 属主规则跨图不落地；曾用 resolution_by 表达双属主（REQ-58/M2，不在闭集） | 写权只认“模块声明 + path_prefix”；整条入口链（EP 的 created_by + wiring）随模块移交，不需要 `resolution_by`；T02 C-08 自检两图注册序、6 模块解析到 0002、并模拟 rev24 删模块只留符号后仍归 0002 | supervisor | rev24 注册时 |
| DEC-14 | 注册门禁靠旗标；W-06 口径不一 | 账本门禁（无 drawing.validated 事件的首次注册缺一项即拒，`E_CHECK_MISSING`）；`--require-checks` 只是重申；T01 C-10 断言五条（仅 registry→拒；仅事件→放行；hash 冲突；同 rev 改内容；带旗标缺一项→2）；本图 W-06（drawing#main → prd_revision#check_milestone）→ `milestone-not-ready.md`（NOT_READY），UNKNOWN 由 T05 `unknown` 夹具证明 | supervisor | T10 收口时 |
| DEC-15 | `PROGRESS` 过期；`generated` 与写权的关系没写 | T10 第一条 C 是真仓库 `plan --write`、第二条 `plan --check`（接受之前必须绿）；`generated` **不是路径写权**：属主仍是 T01，任何任务可用命令重生成（T10 用 `generated`），非属主 `generated` 放行、非属主 `writes` 拒绝各一条反例；T04/T06 收窄 | supervisor | T10 收口时 |
| DEC-16 | 10 条 manual AC 没有人工记录 | T04 建 `dispatch/M1/manual.jsonl`，12 条待填，`status=open` 即未验证 | supervisor | M1 收口轮（到期 2026-11-06） |
| DEC-17 | AC-02 原文要“删 snapshot 后督导 tick”，snapshot 无实现 | 机器半改指真实缓存 HEAD（不声称已验证）；AC-02 由督导写进 `docs/closure/M1.json` 的 `ac_deferred[]`（due_milestone=M5），本图不创建该文件 | supervisor | M1 收口轮 |
| DEC-18 | REQ-03 的 `capability.denied` 没做 | 移交 rev24：实现 + 收据 + AC-05 的人工记录；不能记欠账了事 | supervisor | rev24 注册时（到期 2026-11-06） |
| DEC-19 | AC-30/62 字面 verify 是旧门 | 本图只证明旧门；新门收据是 `scan` 与 `drawing check`；改 AC 需 operator 走 PRD rev12 | supervisor | PRD rev12（若改 AC） |
| DEC-20 | `OWNERS.json` 没有物化时机与写者 | full check 物化：同内容不重写，变化时先校验再原子替换；T02 C-07 落盘 | supervisor | T02 验收时 |
| DEC-21 | AC-61 的状态链没有运行证据 | AC-61 由督导写进 `docs/closure/M1.json` 的 `ac_deferred[]`（due_milestone=M3、destination=M3 施工闭环）；本图不创建该文件、不声称已验证；T07 的静态两半不替代状态链 | supervisor | M1 收口轮 |
| DEC-22 | 干净副本 12 条测试失败（依赖 `.git` 或未跟踪状态） | 单独立交接：owner=supervisor、到期=rev24 注册时、destination=rev24 的任务（改成吃固定夹具或不吃 `.git`）；rev24 重钉 rev11；本图不修这些测试 | supervisor | rev24 注册时 |

### DEC-01 的四张全量表

**写权 vs 引用**：`authority_of` 里的符号只构成**引用**（用于接线与出口归属），**模块写权**由"该模块被列入 modules 表 + 显式移交表"决定。所以 0001 可以在 rev24 里继续引用 `dsh_bridge`/`ledger_core` 的符号，但不再拥有这两个模块的写权。

**符号（10 个，两图都声明）**

| 符号 | DRW-0001 的属主 | 本图 | rev24 的动作 |
|---|---|---|---|
| `drawing#main` | T06 | 写权 T01 | 删 `authority_of`；EP-08 与 W-21 移交本图 |
| `prd#main` | T01 | 写权 T08 | 删 `authority_of`；EP-07 与 W-20 移交本图 |
| `scope_drift#check` | T05 | 写权 T02 | 删 `authority_of`；EP-05 与 W-11 移交本图 |
| `ledger#main` | T01 | 写权 T09 | 删 `authority_of`；EP-02 与 W-03 移交本图 |
| `ledger_core#verify_chain` | T01 | 只引用 | 保留引用（W-05 的输出端），`ledger_core` 的写权随模块归本图 T09 |
| `ledger_core#allowed_roles` | T01 | 只引用 | 保留引用（W-10 / W-19 的能力表），写权同上 |
| `dsh_bridge#main` | T07 | 只引用 | 保留引用（EP-06 的出口）；`dsh_bridge` 的写权归本图 T06 |
| `dsh_bridge#sign_cookie` / `#create_session` / `#send_prompt` | T07 | 只引用 | 保留引用（W-13/14/15）；写权归本图 T06 |

**模块（6 个，两图都声明）**：`drawing`、`scope_drift`、`prd`、`ledger`、`ledger_core`、`dsh_bridge`。写权按 DEC-13 的顺序判：显式移交表 → 最新注册且声明该模块的图；因此 rev24 即便重新登记，也不会把 6 个模块夺回去。`dsh_bridge` 没有符号重叠（0001 的四个符号只作引用）。

**入口命令（4 条，两图都建了）**

| 命令 | DRW-0001 | 本图 | rev24 的动作 |
|---|---|---|---|
| `drawing check` | EP-08（T06 创建） | EP-01（T01） | EP-08 与 W-21 删除，入口归本图 |
| `prd check` | EP-07（T01） | EP-08（T08） | EP-07 与 W-20 删除，入口归本图 |
| `scope_drift check` | EP-05（T05） | EP-07（T02） | EP-05 与 W-11 删除，入口归本图 |
| `ledger verify` | EP-02（T01） | EP-06（T09） | EP-02 与 W-03 删除，入口归本图 |

**接线去向（0001 的每条涉移交接线，rev24 逐条照办）**

| 0001 的接线 | 现在挂在哪 | rev24 的动作 |
|---|---|---|
| W-01 `EP-01 → ledger#main` | `ledger#main` 写权归本图 T09 | 保留 EP-01（`rotate --force`），`to` 改指本图 `ledger#main`；或整条删除、由 EP-06 承担 |
| W-02 `ledger#main → ledger_store#rotate` | `ledger_store` 只 0001 声明 | 保留；`from` 用 0002 的符号**作引用**，不需要 `resolution_by`（整条链随模块移交） |
| W-04 `ledger#main → ledger_store#verify` | 同上 | 同上（`verify --full` 留 0001） |
| W-05 `ledger_store#verify → ledger_core#verify_chain` | `ledger_core` 写权归本图 T09，符号是引用 | 保留；0001 只引用 `verify_chain`，写权归本图 |
| 0001 的 W-06 `EP-03 → ledger#main` | `recover` 解析归 0001 T01 | 保留 EP-03，`to` 改指本图 `ledger#main`，或整条删除 |
| W-03 `EP-02 → ledger#main` | `ledger#main` 写权归本图 | `to` 改指本图符号，或整条删除（`verify --full` 的入口由 rev24 重排） |
| W-07 `ledger#main → ledger_store#recover` | 行为在 0001 T02 | 保留；0001 只引用本图的 `ledger#main`，不需要 `resolution_by` |
| W-11 `EP-05 → scope_drift#check` | 写权归本图 T02 | 删：入口归本图 EP-07 |
| W-12 `EP-06 → dsh_bridge#main` | `dsh_bridge` 写权归本图 T06 | 保留，0001 只引用 `dsh_bridge#main`；`credential_state` 归本图 |
| W-20 `EP-07 → prd#main` | 写权归本图 T08 | 删：入口归本图 EP-08 |
| W-21 `EP-08 → drawing#main` | 写权归本图 T01 | 删：入口归本图 EP-01 |
| W-10 `ledger_store#recover → ledger_core#allowed_roles` | `ledger_core` 写权归本图 | 保留，0001 只引用 |
| W-13 `dsh_bridge#main → sign_cookie` | `dsh_bridge` 写权归本图 T06 | 保留，0001 只引用三个符号 |
| W-14 `dsh_bridge#main → create_session` | 同上 | 同上 |
| W-15 `dsh_bridge#main → send_prompt` | 同上 | 同上 |
| W-16 `prd#main → prd#_full` | `prd#main` 写权归本图 T08 | 删：`prd check` 由本图 EP-08 承担 |
| W-18 `drawing#main → ledger_store#events` | `drawing#main` 写权归本图 T01 | 删：本图 EP-01 承担 |
| EP-03 `ledger recover` | 解析归 0001 T01、行为归 0001 T02 | 若 `ledger#main` 由 0002 接管，EP-03 的 `created_by` 必须改；否则 rev24 明确保留并在 DEC 里写清 |
| EP-04 `plan --check` | `plan` 不在本图模块表 | 保留，无移交 |
| EP-06 `dsh_bridge new` | 模块写权归本图，符号仍是 0001 的引用 | 保留；rev24 不再声明 `dsh_bridge` 模块，只引用四个符号 |

T02 的 C-08 做链级自检：两张真图 + REGISTRY 注册序 → 6 个同名模块的写权都解析到 0002 的任务、交集为空；再模拟 rev24（删 6 个模块声明、只在 `authority_of` 里留符号）→ 写权仍归 0002，证明 `authority_of` 不授予写权。EP-01/02/03/06 的 `created_by` 与整条 wiring 在 rev24 一起改成本图的符号。

## rev16：ledger_core 的写权移交

M2 的收口器要把 `milestone.closed` 加进事件闭集，而事件闭集在 `src/codist/ledger_core.py` 里；本图 T09 已经收口，不能再被派工。所以 rev16 只做一件事：把 `ledger_core` 的写权从本图 T09 移交给 `DRW-0003/T01`（M2 收口器的第一个任务）。

- 机制不变：`HANDOVER["ledger_core"] = ("DRW-0003", "T01")`，`authority_of` 仍是引用、不授予写权（DEC-01 的顺序：显式移交表 → 最新注册且声明该模块的图）。
- 本图的 T09 继续在自己的 `authority_of` 里引用 `ledger_core#verify_chain` 与 `#allowed_roles`，作 wiring 端点用，不再拥有该模块。
- `ownership` 模块的声明从 T02 移到 T11：T02 仍是该模块的实现属主，但已收口，写权跟着移交任务走；T11 只改 HANDOVER 表与一条断言，不改任何实现。
- 本图 `prd` 钉到 rev13：新 revision 必须钉最新已注册版本（REQ-37）。

## rev17：一次性交出 M1 收口需要的写权

rev16 的 T11 只想交 `ledger_core`，撞上了自锁：改 `HANDOVER` 表要 `ownership` 的写权，
而 `ownership` 的写权又只能由 `HANDOVER` 给出。根因不在“交哪个模块”，而在“移交写在源码里”。

rev17 按 REQ-73 把它改成数据：

- 机器块新增 `handover[]`（模块 → 承接图/任务、capability_ref）。属主派生规则①改成读这份数据，
  源码里不再有移交常量；`HANDOVER` 只剩“自持视图”（承接图=声明图）供旧收据核对。
- 生效条件是**承接图已注册**：所以承接图还没出生时，声明不过是记录；承接图一注册，属主立即改指它。
  这样迁移任务能在承接图存在之前动自己的模块，而单点移交不再自锁。
- 同一模块可以有多条：后写的覆盖先写的。rev17 用这个表达“先自持、后交出”——
  `ledger_core` / `drawing` 等模块现在归本图，DRW-0003 注册后归它。

一次性交出的范围（M1 收口真正需要的窗口，不是全部）：`ledger_core`（事件闭集与能力表）、
`drawing`（冻结门）、`checklist`（M2 manual）、`drawing_codes`（新码归宿）、
`ownership`（移交派生本身）、`declarations`、`prd_revision`（事件消费者）。
`ownership` 也交出去，是因为收口器要改“收口后不能再被派工”的判定，而那条判定就在属主派生里；
若 0003 之后还要再动它，走 REQ-74 的重开，不再靠加任务。

写权的收口规矩这一版还没机器化（REQ-73 的“收口任务必须是最后一个任务”与 REQ-74 的重开由
DRW-0003 落地），所以这是一次**被授权的例外**，不是先例：本图没有收口任务，移交由 operator
在 2026-11-01 明确批准（`reqdiscuss/codist/2026-11-01-drawing-lifecycle#01`）。

新增 T12 把 `milestone-not-ready.md` 夹具改成自足 root：它自带 mini PRD、plan 与空账本，
`E_MILESTONE_NOT_READY` 不再随本仓 M1 收口而反转，M1 的证据才不会在 M2 收口时自己变红。


## rev18：T12 改成最小稳定机制

评审指出 rev17 的 T12 有问题：它说“把夹具改成自足 root”，但 M1 的 C-05 命令指的还是旧夹具路径，
所以自足 root 根本救不了那条证据；而且自带 PRD 的自足 root 会随 PRD 每一版漂，等于制造第二个会漂的真相。

rev18 把 T12 缩到最小且可验证的一手：**只把夹具的 `milestone` 从 M2 改指 M6**。
M6 的前置是 M5，M1–M4 期间它永远未收口，因此 `E_MILESTONE_NOT_READY` 不随本仓 M1 收口而反转；
夹具路径与命令不变，M1 的 C-05 一个字都不用动（不碰已受理任务的断言）。

完全自足 root 顺延为 G-10，理由写在 `dispatch/DRW-0002/T12/receipt.md`。


## 边界

- **闭集是白名单，不是格式检查**：未登记键一律拒；新增键只认"REQ/AC + 收据 + 版本升位"三件同时在场。
- **版本门控，不是全局强制**：`@1` 只读兼容——`@1` 图按旧规则校验、不判闭集，所以 rev23 的 `forced` 不报错；新注册必须 `@2`，`@2` 图里的 `forced` 报 `E_DECL_UNKNOWN`。两条不矛盾，区别只在块内 `schema`。
- **本图是最后一次 `@1` 自举**：`@2` 从 rev24 起强制（DEC-03）；本图的新键由 T01 的收据在 `@2` 下补验。
- **属主按模块派生，一个模块一个任务**：判据落在模块而不是符号，因为"同一模块两个任务的 authority"在施工时必然越界。
- **`created` 只吃传入的基线**：`--baseline` 给一份路径表；库里不跑 `git ls-tree`。基线缺失时 `created` 一律无效（报错，不是跳过）。
- **`modified` 的目标必须在非禁区**：`drawings/**` 是 forbidden，永远不能作为 `modified` 的目标；`docs/**` 与根文件可以，且必须写行区间或字段。
- **`OWNERS` 表只长不缩**：条目删除要写理由；同一路径两个属主即拒；`OWNERS.json` 由 full check 物化（同内容不重写、变化时先校验再原子替换，DEC-20）；**别的任务**用 `writes` 认领它报 `E_SCOPE_DECL_INVALID`，属主本人可以。
- **注册幂等可证**：同一 rev 重复校验前后账本事件数相等（`tests.test_registration_idempotent`），首次注册 +1 只在隔离夹具里证；`plan --write` 这类重生成不写事件。
- **决策记录不可变**：五段缺一段即拒；`decision` 段不可改写；"记在 review.md 里"不算归宿。
- **八问缺项即拒注册**：答案为空的键、指不到 REQ/AC 也没有 `DEC-nn` 的答案，都算缺项。
- **PRD 升版不追溯**：旧图钉旧版仍按旧版校验（读 `prd/<id>.rev<n>.json`）；新 revision 必须钉最新；失效判定是 scope 与变更 REQ/AC 求交。
- **里程碑是图纸的输入**：`milestone` 必须在已确认划分里，且前置里程碑已收口才开工；收口器（DRW-0003）在引导期内豁免（DEC-10）。
- **`doctor` 是唯一的环境判定点**：凭据只报 `set` / `unset`，不打印值、不联网、不建会话；`shape_bad` 随 REQ-59 归 DRW-0003。
- **可移植性分两类处置**：判定面 = 被跟踪文件集减去 `dispatch/**` 与 `reqdiscuss/**`（后者是操作记录与需求记录，冻结不判）；文档类必须清理；代码/夹具里用于检测盘符的字面量与反例冻结，进 `docs/PORTABILITY-EXEMPTIONS.json`（reason + 到期日 2026-11-06）；收据分开报"清理 n 处"与"冻结 m 处"，n/m 由收据运行时算，不写死。
- **缓存是缓存，不是真值**：删掉或改坏 `ledger/HEAD.json` 后读面结果与全量回放逐字相同、不追加事件；`ledger/snapshot.json` 在当前实现里不存在，AC-02 的机器半因此改指 HEAD（DEC-17）。
- **账本封套只读**：`verify --schema` / `--payload-limit` 不写事件、不重建、不看 HEAD 缓存代替全量段。
- **注册链是显式注册表**：`drawing.py` 只负责按 `CHECK_MODULES` 延迟导入并调用；门禁只对**首次注册**生效：已注册 = 有效账本链里有同 `(drawing_id, revision)` 且 `drawing_hash` 匹配的 `drawing.validated` 事件（`REGISTRY` 只是索引，冲突报 `E_REGISTRY_MISMATCH`、以账本为准）；已注册版本的重复校验放行，否则要求 `@2` + 六项齐全，缺一项即 `E_CHECK_MISSING`（`--require-checks` 只是重申，`--stage list` 不要求）。本图 rev1…rev14（历史版本，不含 rev15）都是门禁交付前注册的既有版本（账本事件为证，DEC-03）。
- **`docs/PROGRESS.md` 是派生物**：属主是本图 T01、用 `writes` 声明；T01 第一步 `plan --write` 重生成，此后 `plan --check` 必须绿；任何任务都不手改它。

## 环境前提（已知缺口）

- 所有命令都要求 `src/` 在 import 路径上（`PYTHONPATH=src`）。干净的 checkout 直接跑会 `ModuleNotFoundError`；REQ-49 的可编辑安装是 T04/T10 的活。
- **本图仍按 `@1` 注册**：门禁按账本事实，只对尚无 `drawing.validated` 事件的首次注册生效；本图 rev1…rev14（历史版本，不含 rev15）都有事件，按当时的 `@1` 规则注册（DEC-03）。`@2` 与版本表由 T01 同批交付，本图块在 T01 C-04 的隔离副本里以 `@2` 复验。**顺序是 rev14 先注册、T01 后交付门禁**：因此 rev14 是门禁交付前的既有注册；若这个顺序颠倒，rev14 会被判成未登记的新首次注册、按 `@1` 块被拒。
- **18 个模块（派生并集 23、仓库 33 个文件）> REQ-27 的 15**：按 rev10 的例外路径登记，到期日 2026-11-06（DEC-07）。
- **`REQ-59` 已整条移出**（DEC-09）：凭据三态探测随它归 DRW-0003；本图只交 `codist.doctor` 的 M1 部分。
- **`AC-29` 移交 rev24**（DEC-11）：`milestones propose --prd` 现在退 2，修它的 `milestones.py` 归 0001 的 T06，本图不碰；**rev24 必须把 AC-29 写进 scope/traces/任务**，否则 M1 的 L0 仍是 40/41。
- **`AC-02` 的人工半边要等督导**（DEC-12/17）：`codist.supervisor` 是 M5 的东西；本图交缓存等价的机器半与 `dispatch/M1/manual.jsonl`，人工判定在 M1 收口轮填。
- **`doctor` 只做离线判定**：T06 C-03 与 T10 C-05 都跑 `tests.test_doctor`（三态与缺项，期望 0），不碰真实宿主；真实宿主自检随 REQ-59 归 M2（DEC-09）。**不存在 `env-skips.jsonl`**，也没有"跳过留痕"分支。
- **`.tmp-secret.txt` 已由 operator 删除**（提交 `fb5b8eb`）：它从未被跟踪（`.gitignore:10` 的 `.tmp-*` 覆盖、`git ls-files` 与 `git log --all` 皆空），删除不等于轮换，轮换仍需 operator 在仓库外做并留收据，是 M1 收口的阻塞条件（DEC-05）。扫描只扫被跟踪文件集，不含它。
- **干净副本里还有 12 条依赖 `.git` 的测试失败**（`test_contract_author`×8、`test_declaration_tightening`、`test_gitignore_lock_rule`×2、`test_cli_exit`）：不归本图，交接 rev24（DEC-22）。
- **`docs/PROGRESS.md` 当前过期**：本图注册时由 rev5 的账本派生过一次（21:13），之后 rev6 的注册会让它再过期；T01 C-01 负责重生成，收口前 `plan --check` 必须绿。
- **REQ-03 的 `capability.denied` 留痕没做**：0001 明说没做，本图也不做，移交 rev24（DEC-18）；AC-05 不能凭"记欠账"宣称完成。

## 不做什么

不改需求、不改 PRD、不改 `reqdiscuss/**`、不改 `DRW-0001.md`、不写 `drawings/REGISTRY.json` 与账本（校验器除外）。不实现 REQ-56/57/58/59（M2/M4）、不做里程碑收口门禁、不做 `resolution_by` 双属主字段、不实现快照、不实现任务状态机、不做 REQ-03 的拒绝留痕。不碰 `milestones.py`、`prd_consistency.py`（`plan.py` 只运行它的既有子命令，不改实现）。不在本图删 `.tmp-secret.txt`（operator 动作，DEC-05）、不联网、不重启 DSH、不做 git 操作。注册口只有 `drawing.py` 一处，不另起第二份注册实现。

## rev25（A6b：`@6` + ARCH pin + ref rev28，2026-11-05）

本轮把本图升到 `codist/drawing@6`，钉 `ARCH-0001` rev3（`arch_hash=42e3bd4f…`，账本 seq152），只改入口引用与一条历史文字：

- **EP-09 / EP-10** 的 `ref{DRW-0001,25,EP-04}` 升到 `ref{DRW-0001,28,EP-04}`：DRW-0001 rev28 是本轮正在注册的下一版，EP-04（`plan --check`）在 rev26/27/28 三版里签名未变；`entrypoint` 不变。
- **EP-11** 的 `ref{DRW-0004,4,EP-05}` 升到 rev5：rev4 与 rev5 都已注册，EP-05（`{python} -m codist.milestones check`，`created_by:"T04"`）在两版里逐字相同；取最新已注册版本，消掉与 EP-09/EP-10 同类的“ref 落后”欠账。解析链与 e2e 不变。
- **T11** 的 `declarations.created[0].reason` 从“REQ-73 的收据”改成当前语义“REQ-61/AC-78 的数据来源”；变量结构不变。

依赖顺序：DRW-0001 rev28 注册前，本图 `check --stage list` 会报 `E_ENTRY_REF_UNKNOWN_REVISION`（预期）；督导先注册 0001 rev28，再复跑本图。scope / tasks / steps / wiring / 交付物一条未删；`confirmation` 留空。

## rev26（A①-5：修 6 条 findings + 迁 `codist/drawing@7`，2026-11-17）

本轮只改本图：处置 `reviews/DRW-0002.rev25.review.json` 的 3 P1 + 3 P2，并按
`MIN_REGISTERABLE_SCHEMA = 7` 迁到 `@7`；重钉 PRD **rev33**（`133accf1…`）与 ARCH
**rev19**（`9377c816…`）。任务、步骤、traces、AC、scope 的值逐字保留，只做
findings 与真跑暴露的命令修正。

- **F-01**：T07 C-05 与 T12 C-01（以及全部 10 条 CLI 负例步骤）改成外层断言步骤：
  内层命令仍逐字保留，外层同时断言退出 2 与 stdout 首行是点名的 `E_*` 码；T12 X-01
  与 T07 X-05 的 assert 同步写成「退出 2 + 首行码」。真跑输出见 dry-run rev26。
- **F-02**：T10 C-16 改成 `unittest -v` + 外层断言：两个目标用例都出现 `ok`、
  输出无 `skipped`、退出 0；`skip` 即外层退 1。
- **F-03**：T10 的交付物 D-03 真实交付 AC-65 收据，按实际交付在 traces 补
  `REQ-49`/`AC-65`（原先只有 D-03 的 req_refs 引 REQ-05）。
- **F-04**：T10 正文与机器块对齐：C-01 是 `tests.test_plan`（临时根，不写真仓库），
  C-18/C-19 补进表；任务概览改成十二个任务。
- **F-05**：T12 的 must_not 改写为「不得让夹具自带 PRD/账本副本：它读当前根的已有
  输入」；D-01/X-01 承认 M6 已收口后走冻结分支、码仍是 `E_MILESTONE_NOT_READY`。
- **F-06**：`ownership`/`scope_drift`/`prd_revision` 的层改 `service`，`sources` 改
  `cli`，与 ARCH rev19 的模块表一致；本图 `layers` 补 `service` 一层。

`@7` 迁移按四条机械规则补齐：86 个步骤各有 `do`/`intent`/`expect`；66 个交付物各
有 `infrastructure{owner,reason}`；wiring 负例逐条绑 `error_code`；EP-09/EP-10/EP-11 不是本图创建的入口（它们是 DRW-0001/DRW-0004 入口的消费引用）：
EP-10 与 EP-09 逐字重复，按 @7 的「入口=本图创建」口径删除；EP-09/EP-11 保留为引用
入口，各补一条 out-edge 到 `ledger_core#envelope_report`（plan/milestones 读账本时的
真实依赖），命令仍由 T01/T04/T05/T10 的步骤覆盖。
真实干跑逐条记在 `dispatch/DRW-0002/dry-run.md` 的 `## rev26 干跑` 一节。

```codist-drawing
{
  "schema": "codist/drawing@7",
  "drawing_id": "DRW-0002",
  "revision": 26,
  "title": "M1 契约收尾：声明闭集、属主派生、裁决留痕与注册清单",
  "milestone": "M1",
  "prd": {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
  },
  "scope": {
    "req_refs": [
      "REQ-01",
      "REQ-02",
      "REQ-05",
      "REQ-20",
      "REQ-21",
      "REQ-22",
      "REQ-23",
      "REQ-24",
      "REQ-25",
      "REQ-26",
      "REQ-27",
      "REQ-28",
      "REQ-37",
      "REQ-41",
      "REQ-42",
      "REQ-43",
      "REQ-44",
      "REQ-45",
      "REQ-46",
      "REQ-49",
      "REQ-52",
      "REQ-53",
      "REQ-60",
      "REQ-61"
    ],
    "ac_refs": [
      "AC-02",
      "AC-03",
      "AC-04",
      "AC-08",
      "AC-09",
      "AC-30",
      "AC-31",
      "AC-32",
      "AC-33",
      "AC-34",
      "AC-35",
      "AC-36",
      "AC-37",
      "AC-38",
      "AC-39",
      "AC-54",
      "AC-57",
      "AC-58",
      "AC-59",
      "AC-60",
      "AC-61",
      "AC-62",
      "AC-65",
      "AC-68",
      "AC-69",
      "AC-76",
      "AC-77",
      "AC-78",
      "AC-79",
      "AC-80"
    ]
  },
  "entry": "T01",
  "architecture": {
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 19,
      "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"
    },
    "layers": [
      {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": [
          "service",
          "io",
          "cli"
        ]
      },
      {
        "id": "service",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "cli"
        ]
      },
      {
        "id": "io",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "cli"
        ]
      },
      {
        "id": "cli",
        "may_depend_on": [
          "domain",
          "service",
          "io"
        ],
        "must_not_depend_on": []
      }
    ],
    "modules": [
      {
        "id": "drawing_schema",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_schema.py",
        "responsibility": "结构、标识、确认检查与任务 kind 闭集；版本表已移出到 declarations",
        "change_reason": "图纸契约的结构或 kind 语义变化"
      },
      {
        "id": "drawing_codes",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_codes.py",
        "responsibility": "码表闭集（规模由代码单一常量决定）与 fix 文案",
        "change_reason": "拒绝码增删或文案变化"
      },
      {
        "id": "declarations",
        "layer": "domain",
        "path_prefix": "src/codist/declarations.py",
        "responsibility": "声明键闭集、schema 版本表、新增键的三件套判定",
        "change_reason": "声明语言或版本规则变化"
      },
      {
        "id": "decision",
        "layer": "domain",
        "path_prefix": "src/codist/decision.py",
        "responsibility": "五段裁决记录的校验、引用与不可变",
        "change_reason": "裁决记录的段或状态机变化"
      },
      {
        "id": "checklist",
        "layer": "domain",
        "path_prefix": "src/codist/checklist.py",
        "responsibility": "注册前八问、字段认领、prerequisite 闭集与 manual 记录形状",
        "change_reason": "注册门禁的问答或谓词闭集变化"
      },
      {
        "id": "drawing_relations",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_relations.py",
        "responsibility": "步骤入口检查、干跑门禁与 baseline 任务的额外约束",
        "change_reason": "图纸的图级关系判据变化"
      },
      {
        "id": "prd_checks",
        "layer": "domain",
        "path_prefix": "src/codist/prd_checks.py",
        "responsibility": "术语表、闭集名字与 AC 命令可达",
        "change_reason": "PRD 侧一致性判据变化"
      },
      {
        "id": "ledger_core",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_core.py",
        "responsibility": "封套 11 字段、类型闭集、只读封套报告与快照等价判定",
        "change_reason": "封套语义或闭集规模变化"
      },
      {
        "id": "ownership",
        "layer": "service",
        "path_prefix": "src/codist/ownership.py",
        "responsibility": "属主六条派生规则、五类声明的判定、仓库级 OWNERS 表的读写",
        "change_reason": "属主规则或声明判定口径变化"
      },
      {
        "id": "scope_drift",
        "layer": "service",
        "path_prefix": "src/codist/scope_drift.py",
        "responsibility": "只留 diff 解析与按序判定；声明判定已移出到 ownership",
        "change_reason": "diff 解析或判定顺序变化"
      },
      {
        "id": "prd_revision",
        "layer": "service",
        "path_prefix": "src/codist/prd_revision.py",
        "responsibility": "PRD 版本绑定、失效求交与里程碑门（含收口器引导期例外）",
        "change_reason": "版本绑定或里程碑门判据变化"
      },
      {
        "id": "dsh_bridge",
        "layer": "io",
        "path_prefix": "src/codist/dsh_bridge.py",
        "responsibility": "只新增凭据存在性读取（set/unset）；签名与投递仍归 DRW-0001",
        "change_reason": "凭据记录的识别规则变化"
      },
      {
        "id": "sources",
        "layer": "cli",
        "path_prefix": "src/codist/sources.py",
        "responsibility": "锚点核对、锚点基线的默认加载与重写",
        "change_reason": "锚点判定或基线形状变化"
      },
      {
        "id": "drawing",
        "layer": "cli",
        "path_prefix": "src/codist/drawing.py",
        "responsibility": "注册口：阶段顺序、退出码与拒绝码输出",
        "change_reason": "注册阶段顺序或退出码变化"
      },
      {
        "id": "prd",
        "layer": "cli",
        "path_prefix": "src/codist/prd.py",
        "responsibility": "PRD 校验入口的退出码与 warning 出口",
        "change_reason": "PRD 校验命令表面变化"
      },
      {
        "id": "doctor",
        "layer": "cli",
        "path_prefix": "src/codist/doctor.py",
        "responsibility": "环境与凭据存在性的单一判定点，缺项即拒",
        "change_reason": "环境判定项或退出码变化"
      },
      {
        "id": "portability",
        "layer": "cli",
        "path_prefix": "src/codist/portability.py",
        "responsibility": "绝对路径、盘符、主机名与明文凭据扫描；豁免表与清理/冻结两类计数",
        "change_reason": "可移植性判据或豁免范围变化"
      },
      {
        "id": "ledger",
        "layer": "cli",
        "path_prefix": "src/codist/ledger.py",
        "responsibility": "verify 的 schema 与 payload 上限两个只读子模式",
        "change_reason": "账本校验命令表面变化"
      }
    ],
    "forbidden_edges": [
      {
        "from": "domain",
        "to": "io",
        "reason": "纯函数层不得触碰文件系统"
      },
      {
        "from": "domain",
        "to": "cli",
        "reason": "纯函数层不得依赖入口"
      },
      {
        "from": "io",
        "to": "cli",
        "reason": "存储层不得依赖入口；入口只做分发"
      }
    ],
    "ceilings": {
      "file_lines": 400,
      "type_members": 15,
      "method_lines": 60,
      "ratchet_semantics": "entries.line_count 是登记时的实测行数快照；超过 file_lines 的文件必须有一条，且 line_count 不得低于实测（增长即拒）；due 是到期修订号，到期未拆即拒绝该修订注册；消费方归 rev16（G-42）",
      "ratchet_exceptions": [
        {
          "path": "src/codist/ownership.py",
          "lines": 898,
          "owner": "supervisor",
          "due": "rev16",
          "reason": "属主派生、OWNERS 物化与注册口三项职责合一；拆分要同时动 architecture.modules、wiring 与 HANDOVER，不能在一个 fix-only 轮里做"
        },
        {
          "path": "src/codist/prd_revision.py",
          "lines": 455,
          "owner": "supervisor",
          "due": "rev16",
          "reason": "scan 判定、里程碑门与 plan 加载挤在一个模块；拆出 plan 加载前先把 G-34/G-35 的输入完整性判定定稿"
        },
        {
          "path": "tests/test_prd_revision.py",
          "lines": 1130,
          "owner": "supervisor",
          "due": "rev16",
          "reason": "随 prd_revision 一起拆；测试与模块拆分必须同轮，否则属主派生会断"
        },
        {
          "path": "tests/test_ownership.py",
          "lines": 417,
          "owner": "supervisor",
          "due": "rev16",
          "reason": "略超 400；与 ownership.py 拆分同轮处理"
        }
      ]
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.drawing check drawings/DRW-0002.md [--stage list] [--json] [--require-checks]",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "resolution_by": [
          "T11",
          "T04",
          "T03",
          "T05",
          "T07"
        ]
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T05",
        "invoke": "{python} -m codist.prd_revision scan [--root PATH]",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.prd_revision scan",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T06",
        "invoke": "{python} -m codist.doctor --json",
        "auth": "none；离线夹具判定，不联网、不建会话；真实宿主自检归 REQ-59/M2（DEC-09）",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.doctor --json",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T06",
        "invoke": "{python} -m codist.portability check --all [--root PATH] [--paths-from FILE]",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.portability check --all",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-05",
        "kind": "cli",
        "created_by": "T08",
        "invoke": "{python} -m codist.sources check --prd prd/PRD-0001.md [--baseline PATH]",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.sources check --prd prd/PRD-0001.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T09",
        "invoke": "{python} -m codist.ledger verify --schema [--root PATH]",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --schema",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
          "expect_exit": 0
        },
        "resolution_by": [
          "T11"
        ]
      },
      {
        "id": "EP-08",
        "kind": "cli",
        "created_by": "T08",
        "invoke": "{python} -m codist.prd check prd/PRD-0001.md",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-09",
        "kind": "cli",
        "ref": {
          "drawing_id": "DRW-0001",
          "revision": 28,
          "entrypoint": "EP-04",
          "reason": "消费既有 codist.plan 入口（DRW-0001 T04 创建）：本图没有 plan 模块（M2 已移交 DRW-0004），只按 EP-04 的 --check 形式消费；原 --write 步骤改由 tests.test_plan 覆盖生成与过期判定（operator@2026-11-04T19:18 授权）"
        },
        "auth": "none",
        "limits": {
          "timeout_s": 300
        },
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        },
        "resolution_by": [
          "T09"
        ]
      },
      {
        "id": "EP-11",
        "kind": "cli",
        "ref": {
          "drawing_id": "DRW-0004",
          "revision": 5,
          "entrypoint": "EP-05",
          "reason": "本图只读消费 milestones check：这条入口由 DRW-0004 的 T04 创建（milestones 模块的现属主），本图没有 milestones 模块、也没有承载符号，只按 AC-30/AC-62 的验收命令原样消费；T10 C-19 原样执行它的 e2e（operator@2026-11-04T20:35 授权）"
        },
        "auth": "none",
        "limits": {
          "timeout_s": 300
        },
        "e2e": {
          "cmd": "{python} -m codist.milestones check",
          "expect_exit": 0
        },
        "resolution_by": [
          "T09"
        ]
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "drawing#main",
        "negative_case": "模块没有 wiring 的坏图在注册口退 2，stdout 首行 E_MODULE_UNREACHABLE",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/relations/module-unreachable.md",
          "expect_exit": 2,
          "error_code": "E_MODULE_UNREACHABLE"
        }
      },
      {
        "id": "W-02",
        "from": "drawing#main",
        "to": "declarations#check",
        "negative_case": "未登记声明键退出 2，stdout 首行 E_DECL_UNKNOWN 并点名键；与 W-08 同一条命令 shared-by-design（同一条拒绝同时证明声明闭集与码表 fix）",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/declarations/unknown-key.md",
          "expect_exit": 2,
          "error_code": "E_DECL_UNKNOWN"
        }
      },
      {
        "id": "W-03",
        "from": "drawing#main",
        "to": "drawing_schema#check_structure",
        "negative_case": "缺 scope 的图只报结构错，退出 2、首行 E_SCOPE_EMPTY，且不写产物",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/declarations/missing-scope.md",
          "expect_exit": 2,
          "error_code": "E_SCOPE_EMPTY"
        }
      },
      {
        "id": "W-04",
        "from": "drawing#main",
        "to": "checklist#check",
        "negative_case": "八问缺项退出 2，首行 E_CHECKLIST_MISSING 并点名缺的那一问",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/declarations/missing-question.md",
          "expect_exit": 2,
          "error_code": "E_CHECKLIST_MISSING"
        }
      },
      {
        "id": "W-05",
        "from": "drawing#main",
        "to": "decision#check",
        "negative_case": "五段缺一退出 2，首行 E_DECISION_INCOMPLETE 并点名缺的段",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/declarations/decision-incomplete.md",
          "expect_exit": 2,
          "error_code": "E_DECISION_INCOMPLETE"
        }
      },
      {
        "id": "W-06",
        "from": "drawing#main",
        "to": "prd_revision#check_milestone",
        "negative_case": "M6 已收口走冻结分支：drawing check 坏图退出 2，首行 E_MILESTONE_NOT_READY（UNKNOWN 由 T05 的 unknown 夹具证明）",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md",
          "expect_exit": 2,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-07",
        "from": "drawing#main",
        "to": "drawing_relations#check_relations",
        "negative_case": "步骤用到后置任务创建的入口时退出 2，首行 E_STEP_USES_LATER_ENTRYPOINT",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/relations/step-uses-later-entrypoint.md",
          "expect_exit": 2,
          "error_code": "E_STEP_USES_LATER_ENTRYPOINT"
        }
      },
      {
        "id": "W-08",
        "from": "declarations#check",
        "to": "drawing_codes#spec",
        "negative_case": "拒绝时从码表取 fix 打印（首行码 + 次行 fix）；与 W-02 同一条命令 shared-by-design：同一条拒绝分别证明声明闭集与码表 fix 两个端点",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/declarations/unknown-key.md",
          "expect_exit": 2,
          "error_code": "E_DECL_UNKNOWN"
        }
      },
      {
        "id": "W-09",
        "from": "entrypoint:EP-02",
        "to": "prd_revision#main",
        "negative_case": "有失效图退出 2，首行 E_PRD_HASH_MISMATCH；输入缺失走 3",
        "e2e": {
          "cmd": "{python} -m codist.prd_revision scan --root .",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale",
          "expect_exit": 2,
          "error_code": "E_PRD_HASH_MISMATCH"
        }
      },
      {
        "id": "W-10",
        "from": "prd_revision#main",
        "to": "prd_revision#stale_drawings",
        "negative_case": "里程碑不在已确认划分里退出 2，首行 E_MILESTONE_UNKNOWN",
        "e2e": {
          "cmd": "{python} -m codist.prd_revision scan --root .",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown",
          "expect_exit": 2,
          "error_code": "E_MILESTONE_UNKNOWN"
        }
      },
      {
        "id": "W-11",
        "from": "entrypoint:EP-07",
        "to": "scope_drift#check",
        "negative_case": "坏图夹具里 T02 声明了有主路径的 writes：退出 2 且首行 E_SCOPE_DECL_INVALID，不写任何文件",
        "e2e": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt",
          "expect_exit": 2,
          "error_code": "E_SCOPE_DECL_INVALID"
        }
      },
      {
        "id": "W-12",
        "from": "scope_drift#check",
        "to": "ownership#owner_of",
        "negative_case": "路径不属于任何模块也不在 OWNERS 表里退出 2，首行 E_OWNER_UNKNOWN",
        "e2e": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/unknown-owner.diff --drawing drawings/DRW-0002.md --task T02 --baseline tests/fixtures/owners/head.txt",
          "expect_exit": 2,
          "error_code": "E_OWNER_UNKNOWN"
        }
      },
      {
        "id": "W-13",
        "from": "checklist#check",
        "to": "decision#check",
        "negative_case": "八问的答案指到不存在的 DEC 号时退出 2，首行 E_CHECKLIST_DANGLING",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/declarations/dangling-decision.md",
          "expect_exit": 2,
          "error_code": "E_CHECKLIST_DANGLING"
        }
      },
      {
        "id": "W-14",
        "from": "entrypoint:EP-03",
        "to": "doctor#main",
        "negative_case": "缺记录的凭据文件让 doctor 退出 2，stderr 首行 E_DOCTOR_MISSING；与 W-15 同一条命令 shared-by-design（EP 边与符号边各证一次）",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_doctor",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.doctor --credentials tests/fixtures/dsh/credentials-no-record.yaml",
          "expect_exit": 2,
          "error_code": "E_DOCTOR_MISSING"
        }
      },
      {
        "id": "W-15",
        "from": "doctor#main",
        "to": "dsh_bridge#credential_state",
        "negative_case": "记录键不在时报 unset 并让 doctor 退出 2，stderr 首行 E_DOCTOR_MISSING；与 W-14 同一条命令 shared-by-design",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_doctor",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.doctor --credentials tests/fixtures/dsh/credentials-no-record.yaml",
          "expect_exit": 2,
          "error_code": "E_DOCTOR_MISSING"
        }
      },
      {
        "id": "W-16",
        "from": "entrypoint:EP-04",
        "to": "portability#check",
        "negative_case": "命中盘符与明文凭据时退出 2：首行是清理/冻结计数，随后 E_PORT_PATH/E_PORT_SECRET 各点名文件与行号",
        "e2e": {
          "cmd": "{python} -m codist.portability check --all",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky",
          "expect_exit": 2,
          "error_code": "E_PORT_PATH"
        }
      },
      {
        "id": "W-17",
        "from": "entrypoint:EP-05",
        "to": "sources#check_baseline",
        "negative_case": "基线里有的锚点消失时退出 2，输出点名 E_ANCHOR_MISSING 与两条锚点",
        "e2e": {
          "cmd": "{python} -m codist.sources check --prd prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.sources check --prd prd/PRD-0001.md --baseline tests/fixtures/sources/baseline-missing.json",
          "expect_exit": 2,
          "error_code": "E_ANCHOR_MISSING"
        }
      },
      {
        "id": "W-18",
        "from": "entrypoint:EP-06",
        "to": "ledger#main",
        "negative_case": "payload 超过 4 KiB 退出 2，首行 E_PAYLOAD_TOO_LARGE",
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --schema",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --payload-limit --root tests/fixtures/ledger-payload/oversize",
          "expect_exit": 2,
          "error_code": "E_PAYLOAD_TOO_LARGE"
        }
      },
      {
        "id": "W-19",
        "from": "ledger#main",
        "to": "ledger_core#envelope_report",
        "negative_case": "封套字段缺失或 type 不在闭集时退出 2，首行 E_LEDGER_SCHEMA",
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --schema",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/ledger-payload/bad-envelope",
          "expect_exit": 2,
          "error_code": "E_LEDGER_SCHEMA"
        }
      },
      {
        "id": "W-20",
        "from": "entrypoint:EP-08",
        "to": "prd#main",
        "negative_case": "坏 PRD 在入口被结构性拒绝：JSON 问题列表首条是 E_FIELD_MISSING（缺 schema）；与 W-21 同一条命令 shared-by-design",
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd check tests/fixtures/prd/glossary-missing.md",
          "expect_exit": 2,
          "error_code": "E_FIELD_MISSING"
        }
      },
      {
        "id": "W-21",
        "from": "prd#main",
        "to": "prd_checks#check_glossary",
        "negative_case": "同一夹具的问题列表里含 E_TERM_UNDEFINED（术语 UNKNOWN_TERM 未定义）；与 W-20 同一条命令 shared-by-design",
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd check tests/fixtures/prd/glossary-missing.md",
          "expect_exit": 2,
          "error_code": "E_TERM_UNDEFINED"
        }
      },
      {
        "id": "W-22",
        "from": "drawing#main",
        "to": "ownership#owner_of",
        "negative_case": "注册时属主派生失败退出 2，首行 E_OWNER_DUPLICATE（同一路径两个属主），且不写出新表",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/owners/owner-conflict.md",
          "expect_exit": 2,
          "error_code": "E_OWNER_DUPLICATE"
        }
      },
      {
        "id": "W-23",
        "from": "entrypoint:EP-09",
        "to": "ledger_core#envelope_report",
        "negative_case": "EP-09 的 plan --check 读账本时依赖 ledger_core 的封套判定：坏封套退 2 且首行 E_LEDGER_SCHEMA",
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/ledger-payload/bad-envelope",
          "expect_exit": 2,
          "error_code": "E_LEDGER_SCHEMA"
        }
      },
      {
        "id": "W-24",
        "from": "entrypoint:EP-11",
        "to": "ledger_core#envelope_report",
        "negative_case": "EP-11 的 milestones check 读账本 pin 时同样依赖 ledger_core：坏封套退 2 且首行 E_LEDGER_SCHEMA；与 W-23 同一条命令 shared-by-design",
        "e2e": {
          "cmd": "{python} -m codist.milestones check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/ledger-payload/bad-envelope",
          "expect_exit": 2,
          "error_code": "E_LEDGER_SCHEMA"
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "声明闭集、schema 升位与注册口",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,33)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/declarations.py",
          "shape": "21 键闭集（含 owners/decisions/decision_refs/checklist，删 forced），每键登记 req_refs/ac_refs/since_schema；未登记键报 E_DECL_UNKNOWN，新增键缺 REQ/AC、缺收据或缺升位报 E_DECL_NOT_REGISTERED",
          "req_refs": [
            "REQ-21",
            "REQ-22",
            "REQ-23",
            "REQ-24",
            "REQ-25",
            "REQ-26",
            "REQ-27"
          ],
          "infrastructure": {
            "owner": "declarations",
            "reason": "21 键闭集与版本表的实现归宿"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "schema 版本表与门控",
          "shape": "支持 @1 与 @2：@1 只读兼容、不判闭集；新 revision 首次注册必须 @2，@2 里 forced 报 E_DECL_UNKNOWN；未知值报 E_SCHEMA_UNSUPPORTED。@2 复验在隔离副本：临时 root 备好 PRD 产物、registry、账本夹具与本块重签后的 @2 副本（避开 E_REVISION_REWRITTEN 与空 registry 首签两个坑），跑 full 通过；真仓库字节 sha256 前后不变。本图 rev1…rev14（历史版本，不含 rev15） 都是门禁交付前注册的既有版本（注册表事实，DEC-03）。",
          "req_refs": [
            "REQ-22",
            "REQ-45"
          ],
          "infrastructure": {
            "owner": "declarations",
            "reason": "版本门控由 declarations 的版本表判定"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "drawing#register_check 与 CHECK_MODULES",
          "shape": "drawing.py 按 CHECK_MODULES 延迟导入。门禁只对**首次注册**生效：已注册 = 有效账本链里存在同 (drawing_id, revision) 且 drawing_hash 匹配的 drawing.validated 事件；REGISTRY 只是索引，冲突报 E_REGISTRY_MISMATCH（以账本为准）。已注册版本的重复校验放行；否则必须 @2 + 六项齐全，缺一项 E_CHECK_MISSING；同 rev 改内容 E_REVISION_REWRITTEN。rev1…rev14（含本稿） 都有事件（账本事实，不是豁免）",
          "req_refs": [
            "REQ-22",
            "REQ-23"
          ],
          "infrastructure": {
            "owner": "drawing",
            "reason": "注册口的阶段顺序与延迟导入归 drawing"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "docs/DRAWING-CODES.md 与终态码表预登记",
          "shape": "码表文档移出 reqdiscuss/**，每个码一行（码、组、fix、归属任务），规模从闭集常量派生、不写字面量；本图涉及的新码一次登记（E_DECL_*、E_OWNER_*、E_REGISTRY_MISMATCH、E_DECISION_*、E_CHECKLIST_*、E_STEP_*、E_CHECK_*、E_MILESTONE_*、E_PORT_*、E_ANCHOR_*、E_TERM_*、E_LEDGER_SCHEMA、E_PAYLOAD_TOO_LARGE 等），每个都带 fix 与归属任务",
          "req_refs": [
            "REQ-25",
            "REQ-26"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "码表文档与预登记是本任务的收据"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "声明夹具与三份收据测试",
          "shape": "tests/fixtures/declarations/ 三份 @2 最小图纸；tests/test_declaration_model.py、tests/test_declaration_at2.py（隔离副本 @2 复验）、tests/test_check_registry.py 五条断言：①只有 registry 条目、没有事件 → 拒；②只有事件 → 放行；③两者 hash 冲突 → E_REGISTRY_MISMATCH；④同 rev 改内容 → E_REVISION_REWRITTEN；⑤已注册版本（如 rev12）带 --require-checks 且缺一项 → 退 2",
          "req_refs": [
            "REQ-27",
            "REQ-45",
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "声明夹具与收据测试由本任务交付"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/test_plan.py",
          "shape": "临时根上覆盖 PROGRESS 生成、缺失与过期判定；不写真仓库",
          "req_refs": [
            "REQ-21"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "既有 M1 收据测试，被 T01 C-01 与 T10 C-01 引用"
          }
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/test_drawing_codes_have_fix.py",
          "shape": "终态码闭集每个码都有 fix 与归属任务",
          "req_refs": [
            "REQ-25"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "既有 M1 收据测试，被 T01 C-07 引用"
          }
        },
        {
          "id": "D-08",
          "kind": "artifact",
          "name": "tests/test_drawing_contract.py",
          "shape": "产物、确认与 kind 闭集的合同面收据",
          "req_refs": [
            "REQ-21"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "既有 M1 收据测试，被 T01/T04/T07 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "未登记键报 E_DECL_UNKNOWN；新增键缺三件套报 E_DECL_NOT_REGISTERED；@2 下 forced 被拒，@1 下不判（版本门控）"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "PROGRESS 重生成后 plan --check 退出 0；再跑一次 plan --check 仍 0"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-11",
          "assert": "注册幂等：同 rev 重复校验前后账本事件数相等（+0）；首次注册 +1 在隔离夹具里另证；DRW-0002 的已注册 rev 集合逐条仍在"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-06",
          "assert": "DRW-0001 rev23 在 @1 下 full check 仍退出 0，且不写任何产物"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-04",
          "assert": "隔离副本：测试把本图机器块读进内存、schema 改 @2、写测试自建的临时目录后跑 full 通过；@2 下 forced 被拒；同一块在 @1 下不判闭集；本次签署稿的源文件与冻结产物 sha256 前后不变（不写死具体 rev）"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-07",
          "assert": "终态码全部登记且每个带 fix；文档里没有硬编码规模数字，计数由闭集常量派生"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-08",
          "assert": "AC-31/32/33/36 四条与 kind 闭集全绿；task kind 闭集含 baseline，yellow 被拒"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-09",
          "assert": "全量 discover 0 失败；drawing_schema.py 行数净减且未越过 400"
        },
        {
          "id": "X-09",
          "kind": "machine",
          "run": "C-10",
          "assert": "五条断言成立：①只有 registry 条目无事件 → 拒；②只有 drawing.validated 事件 → 重复校验放行；③两者 hash 冲突 → E_REGISTRY_MISMATCH；④同 rev 改内容 → E_REVISION_REWRITTEN；⑤已注册版本（如 rev12）带 --require-checks 缺一项 → 退 2"
        }
      ],
      "must_not": [
        "不得在 @2 闭集里给 forced 留位置，也不得为兼容保留第二条声明入口",
        "不得按当前常量判版本：@1 图必须仍按旧规则可读",
        "不得在注册失败时写出 rev 产物或 registry 条目",
        "不得改 PRD 侧码表（codes.py）的数字"
      ],
      "steps": [
        {
          "n": 1,
          "action": "重生成进度表：先在临时根覆盖生成与过期判定，不写真仓库",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_plan",
            "expect_exit": 0
          },
          "do": "重生成进度表：先在临时根覆盖生成与过期判定，不写真仓库",
          "intent": "green",
          "expect": "tests.test_plan 全绿，退出 0：docs/PROGRESS.md 的生成、缺失与过期判定都被覆盖（AC-32/AC-77 的前置）"
        },
        {
          "n": 2,
          "action": "进度表与账本一致",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.plan --check",
            "expect_exit": 0
          },
          "do": "进度表与账本一致",
          "intent": "green",
          "expect": "`{python} -m codist.plan --check` 退出 0 并打印与派生结果一致（AC-32）"
        },
        {
          "n": 3,
          "action": "实现声明闭集、版本门控与三件套判定，跑 AC-77 的收据",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_declaration_model",
            "expect_exit": 0
          },
          "do": "实现声明闭集、版本门控与三件套判定，跑 AC-77 的收据",
          "intent": "green",
          "expect": "tests.test_declaration_model 全绿：未登记键报 E_DECL_UNKNOWN、缺三件套报 E_DECL_NOT_REGISTERED、@2 下 forced 被拒（AC-77）"
        },
        {
          "n": 4,
          "action": "在隔离副本里把本图块改成 @2 跑 full（不动已登记字节）",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_declaration_at2",
            "expect_exit": 0
          },
          "do": "在隔离副本里把本图块改成 @2 跑 full（不动已登记字节）",
          "intent": "green",
          "expect": "tests.test_declaration_at2 全绿：副本里 @2 full 通过；源文件与冻结产物 sha256 前后不变（AC-77/AC-32）"
        },
        {
          "n": 5,
          "action": "对本次签署稿（rev26）做重复 full 校验（在临时副本里跑，不写真仓库）",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "对本次签署稿（rev26）做重复 full 校验（在临时副本里跑，不写真仓库）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0002.md 退出 0：注册口按本稿签名与六项检查放行（AC-31/AC-32）"
        },
        {
          "n": 6,
          "action": "旧图在 @6 下 full check 仍通过（版本门控不是全局强制）",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0001.md",
            "expect_exit": 0
          },
          "do": "旧图在 @6 下 full check 仍通过（版本门控不是全局强制）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0001.md 退出 0：旧图按它自己的版本规则校验（AC-31）"
        },
        {
          "n": 7,
          "action": "终态码进表（含 E_REGISTRY_MISMATCH）、文档移出 reqdiscuss 且各自带 fix",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m unittest tests.test_drawing_codes_have_fix",
            "expect_exit": 0
          },
          "do": "终态码进表（含 E_REGISTRY_MISMATCH）、文档移出 reqdiscuss 且各自带 fix",
          "intent": "green",
          "expect": "tests.test_drawing_codes_have_fix 全绿：每个终态码都有 fix 与归属（AC-35）"
        },
        {
          "n": 8,
          "action": "补合同面收据：产物、确认、kind 闭集（字段认领在 T04）",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest tests.test_drawing_contract",
            "expect_exit": 0
          },
          "do": "补合同面收据：产物、确认、kind 闭集（字段认领在 T04）",
          "intent": "green",
          "expect": "tests.test_drawing_contract 全绿：产物、确认与 kind 闭集（AC-31/AC-33/AC-36/AC-61）"
        },
        {
          "n": 9,
          "action": "全量回归（PROGRESS 已写新）",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          },
          "do": "全量回归（PROGRESS 已写新）",
          "intent": "green",
          "expect": "`{python} -m unittest discover -s tests -t .` 退出 0，0 failures / 0 errors"
        },
        {
          "n": 10,
          "action": "注册事实来自账本：仅 registry 拒、仅事件放行、冲突、同 rev 改内容、带旗标缺一项各自报码（五条断言）",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m unittest tests.test_check_registry",
            "expect_exit": 0
          },
          "do": "注册事实来自账本：仅 registry 拒、仅事件放行、冲突、同 rev 改内容、带旗标缺一项各自报码（五条断言）",
          "intent": "green",
          "expect": "tests.test_check_registry 全绿：五条断言各自命中（AC-77）"
        },
        {
          "n": 11,
          "action": "注册幂等：前后事件数相等",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m unittest tests.test_registration_idempotent",
            "expect_exit": 0
          },
          "do": "注册幂等：前后事件数相等",
          "intent": "green",
          "expect": "tests.test_registration_idempotent 全绿：同 rev 重复校验前后事件数相等（AC-78 幂等面）"
        },
        {
          "n": 12,
          "action": "执行 AC-32 的验收命令：只读列一遍 DRW-0001（入口 EP-01 的 --stage list 形态，不写产物）",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0001.md",
            "expect_exit": 0
          },
          "do": "执行 AC-32 的验收命令：只读列一遍 DRW-0001（入口 EP-01 的 --stage list 形态，不写产物）",
          "intent": "green",
          "expect": "drawing check --stage list drawings/DRW-0001.md 退出 0，只读列出且不写产物（AC-32）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08",
          "C-09",
          "C-10",
          "C-11",
          "C-12"
        ],
        "fail": [
          "C-02 退出 2（plan --write 没把进度表写新）",
          "C-04 通过但夹具其实是 @1（空转）",
          "C-06 通过是因为 @1 被当成未知版本跳过",
          "C-09 出现改动前就通过、改动后失败的用例",
          "C-10 通过但缺检查器只在加 --require-checks 时才拒"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-21",
          "REQ-22",
          "REQ-23",
          "REQ-24",
          "REQ-25",
          "REQ-26",
          "REQ-27",
          "REQ-45",
          "REQ-61"
        ],
        "ac_refs": [
          "AC-31",
          "AC-32",
          "AC-33",
          "AC-34",
          "AC-35",
          "AC-36",
          "AC-37",
          "AC-61",
          "AC-77"
        ]
      },
      "touches": [
        "errors",
        "typing",
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "drawing#main",
          "drawing_codes#spec",
          "declarations#check"
        ],
        "created": [
          {
            "path": "tests/fixtures/declarations/unknown-key.md",
            "reason": "声明闭集的反例夹具，块内显式 codist/drawing@2"
          },
          {
            "path": "tests/fixtures/declarations/missing-scope.md",
            "reason": "结构错短路的反例夹具，块内显式 @2"
          },
          {
            "path": "tests/fixtures/declarations/bad-confirmation.md",
            "reason": "确认面反例夹具（码表 fix 的打印路径），块内显式 @2"
          },
          {
            "path": "tests/test_declaration_model.py",
            "reason": "AC-77 的收据（闭集与三件套）"
          },
          {
            "path": "tests/test_declaration_at2.py",
            "reason": "本图块改 @2 后的 full 复验收据"
          },
          {
            "path": "tests/test_check_registry.py",
            "reason": "缺检查器必须被拒的收据（默认门禁）"
          },
          {
            "path": "tests/test_registration_idempotent.py",
            "reason": "注册幂等的收据（前后事件数相等）"
          }
        ],
        "idempotency": {
          "key": [
            "drawing_id",
            "revision",
            "drawing_hash"
          ],
          "unique": [
            "drawing_id",
            "revision"
          ],
          "transaction": "单写者持锁内完成事件、产物与 registry；重复校验不追加"
        },
        "error_taxonomy": [
          "input",
          "conflict",
          "not_found",
          "system"
        ],
        "new_types": [
          {
            "name": "DeclarationKey",
            "kind": "enum"
          },
          {
            "name": "DrawingSchemaVersion",
            "kind": "enum"
          }
        ],
        "contracts": [
          {
            "name": "codist/drawing",
            "version": "2",
            "breaking": true
          },
          {
            "name": "codist/declarations",
            "version": "1",
            "breaking": false
          }
        ],
        "decision_refs": [
          "DEC-02",
          "DEC-03",
          "DEC-14",
          "DEC-15"
        ],
        "writes": [
          "docs/PROGRESS.md"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "属主派生与仓库级 OWNERS",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,33)",
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/ownership.py",
          "shape": "写权派生（AC-78 rev11）：路径等于模块 path_prefix 且命中本图 modules 声明 → 该模块；authority_of 只作引用。判定按序：①先按 DEC-01 移交表定归属 ②无移交时数候选声明：两图都声明 → E_OWNER_DUPLICATE，唯一才返回该模块 ③模块测试最长前缀 ④仓库级 OWNERS ⑤校验器产物 ⑥任务产物 ⑦兜底 E_OWNER_UNKNOWN",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "ownership",
            "reason": "六条派生规则与 owner_of 的实现归宿"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "OWNERS.json",
          "shape": "33 条：20 个入口级测试（11 份既有 + 9 份本图新增）+ 9 份文档 + 3 份新文档 + docs/PROGRESS.md；一文件一属主、reason 必填、按路径列出（顺序不参与判定）；同路径两属主报 E_OWNER_DUPLICATE；模块测试按规则②派生不进表，夹具走 created 不进表；表由任何一次 full check 物化（同内容不重写、变化时先校验再原子替换，DEC-20）",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "ownership",
            "reason": "OWNERS 表由 ownership 在 full check 物化"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "scope_drift 先拆再加",
          "shape": "539 行拆到 ≤400：diff 解析与按序判定留在 scope_drift.py，声明形状与目标判定移入 ownership.py，净增 0；@2 语义下删 forced；created 只吃 --baseline（不跑 git）；modified 判行区间与字段并覆盖纯删除",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "scope_drift",
            "reason": "diff 解析与按序判定的实现归宿"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_ownership.py 与 tests/test_scope_drift_owners.py",
          "shape": "AC-78 收据：写权按“模块声明 + path_prefix”判、最长前缀、writes 越权（src/** 与模块测试本人也不许用 writes，只能按模块声明）、本人对 OWNERS 路径的 writes/modified 放行与非本人认领的拒绝各一组、created 正反例、modified 纯删除与越区、OWNERS 冲突、无移交条目且两图双声明 → E_OWNER_DUPLICATE 的负例、目录前缀覆盖子树、非属主 generated 放行",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "收据测试集合；单文件归宿见 D-06/D-07"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "夹具 tests/fixtures/owners/、tests/fixtures/scope-drift/ 与两份坏图",
          "shape": "owners/head.txt（基线路径表）、owners-sample.json、owners-conflict.json、owner-conflict.md（源图级属主冲突的坏图）、illegal-writes.md（T02 声明了有主路径 writes 的坏图）；scope-drift/owned.diff、unknown-owner.diff、created.diff，共八份夹具/坏图；另 tests/test_owner_handover.py 是收据测试，合计 9 条 created",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "owners/ 与 scope-drift/ 夹具由本任务交付"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/test_ownership.py",
          "shape": "六条派生、最长前缀、writes 越权与 OWNERS 冲突",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "既有 M1 收据测试，被 T02 C-01 与 T11 C-02 引用"
          }
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/test_scope_drift_owners.py",
          "shape": "五类声明与 created/modified 基线判定",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "既有 M1 收据测试，被 T02 C-02 与 T11 C-02 引用"
          }
        },
        {
          "id": "D-08",
          "kind": "artifact",
          "name": "tests/test_scope_drift.py",
          "shape": "既有越界判定回归",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "既有 M1 收据测试，被 T02 C-06 引用"
          }
        },
        {
          "id": "D-09",
          "kind": "artifact",
          "name": "tests/fixtures/scope-drift/import-only.diff",
          "shape": "只改 import 行的迁移 diff（正例）",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "既有 M1 夹具，被 T02 C-03 与 T10 C-09 引用"
          }
        },
        {
          "id": "D-10",
          "kind": "artifact",
          "name": "tests/fixtures/scope-drift/undeclared.diff",
          "shape": "未声明路径的 diff（负例）",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "既有 M1 夹具，被 T02 C-04 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "六条派生规则各自成立；模块测试按最长前缀；writes 认领 src/** 或模块测试报 E_SCOPE_DECL_INVALID；OWNERS 同路径两属主报 E_OWNER_DUPLICATE；无移交条目且两图双声明 → E_OWNER_DUPLICATE"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "created 吃基线（缺席放行、在基线里拒）；modified 的纯删除与越区各自被拒；forced 在 @2 语义下不再是合法声明"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "import-only.diff 退出 0：只改 import 行的旧图迁移在新判定下仍放行"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-05",
          "assert": "坏图（非法 writes）退出 2 且首行含 E_SCOPE_DECL_INVALID；命令前后工作树无新增或改动文件"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-06",
          "assert": "scope_drift.py ≤400 行且净增 0；既有越界判定用例一条不少"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-08",
          "assert": "两图注册序成立；先按 DEC-01 移交表，6 个同名模块写权解析到 0002；模拟 rev24（删 6 模块、只留符号）后仍归 0002，且整条入口链（入口清单、wiring、created_by、符号引用）都在本图一侧"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-02",
          "assert": "OWNERS 路径的写权：属主本人的 writes 放行（T01 的 docs/PROGRESS.md、T06 的 8 份 docs 各有正例）；别的任务认领同一路径报 E_SCOPE_DECL_INVALID；非属主用 generated 重生成放行、用 writes 拒绝"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-04",
          "assert": "undeclared.diff 退出 2 且首行含 E_SCOPE_DRIFT：与 X-03 成对"
        }
      ],
      "must_not": [
        "不得读工作区的 git 状态：基线由 --baseline 显式传入",
        "不得把 OWNERS 表做成 per-task 例外；forced 这类按文件指名的后门一律删除",
        "不得要求全仓一次性登记：只判被改路径",
        "不得让写入逻辑继续堆进 scope_drift.py：净增必须为 0"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现六条派生规则与 OWNERS 表读写，跑 AC-78 的收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_ownership",
            "expect_exit": 0
          },
          "do": "实现六条派生规则与 OWNERS 表读写，跑 AC-78 的收据",
          "intent": "green",
          "expect": "tests.test_ownership 全绿：六条派生、最长前缀、writes 越权与 OWNERS 冲突各自被拒（AC-78）"
        },
        {
          "n": 2,
          "action": "把声明判定搬进 ownership，跑五类声明的正反例",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_scope_drift_owners",
            "expect_exit": 0
          },
          "do": "把声明判定搬进 ownership，跑五类声明的正反例",
          "intent": "green",
          "expect": "tests.test_scope_drift_owners 全绿：created 基线、modified 纯删除与越区、forced 在 @2 下失效（AC-78）"
        },
        {
          "n": 3,
          "action": "旧图的 import_only 迁移在新判定下仍放行",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
            "expect_exit": 0
          },
          "do": "旧图的 import_only 迁移在新判定下仍放行",
          "intent": "green",
          "expect": "`{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` 退出 0（AC-78）"
        },
        {
          "n": 4,
          "action": "跑 undeclared.diff 负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_SCOPE_DRIFT') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑 undeclared.diff 负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01` 退出 2 且 stdout 首行是 `E_SCOPE_DRIFT`（AC-78 负例）"
        },
        {
          "n": 5,
          "action": "跑非法 writes 坏图负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_SCOPE_DECL_INVALID') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑非法 writes 坏图负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt` 退出 2 且 stdout 首行是 `E_SCOPE_DECL_INVALID`"
        },
        {
          "n": 6,
          "action": "regression：既有越界判定用例仍绿，scope_drift 已拆到 400 行内",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_scope_drift",
            "expect_exit": 0
          },
          "do": "regression：既有越界判定用例仍绿，scope_drift 已拆到 400 行内",
          "intent": "green",
          "expect": "tests.test_scope_drift 全绿：既有越界判定一条不少，scope_drift.py ≤400 行（AC-78）"
        },
        {
          "n": 7,
          "action": "本图注册时物化 OWNERS.json（在临时副本里跑，不写真仓库）",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "本图注册时物化 OWNERS.json（在临时副本里跑，不写真仓库）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0002.md 退出 0 且 OWNERS.json 落盘（AC-78/DEC-20）"
        },
        {
          "n": 8,
          "action": "两图自检：移交表优先 + 模块声明；模拟 rev24 后整条入口链仍归本图",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest tests.test_owner_handover",
            "expect_exit": 0
          },
          "do": "两图自检：移交表优先 + 模块声明；模拟 rev24 后整条入口链仍归本图",
          "intent": "green",
          "expect": "tests.test_owner_handover 全绿：两图注册序成立，6 个同名模块写权解析到 0002（AC-78/DEC-13）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08"
        ],
        "fail": [
          "C-03 通过但 judge 退化成按文件名或前缀放行",
          "C-05 退 2 但首行不是 E_SCOPE_DECL_INVALID（例如先被 forbidden 拦）",
          "C-02 通过但基线仍从 git 读",
          "C-06 通过但 scope_drift.py 仍在 400 行以上",
          "C-08 通过但两图交集非空（移交表没生效）"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-61"
        ],
        "ac_refs": [
          "AC-78"
        ]
      },
      "touches": [
        "errors",
        "output",
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "scope_drift#check"
        ],
        "owners": [
          {
            "path": "AGENTS.md",
            "owner": "DRW-0002/T06",
            "reason": "项目规则文件：本图只改第 10 行的机器路径描述（modified 声明的目标）"
          },
          {
            "path": "docs/DSH-BRIDGE.md",
            "owner": "DRW-0002/T06",
            "reason": "DSH 通道配方：清理盘符路径"
          },
          {
            "path": "docs/HANDOFF-REV18.md",
            "owner": "DRW-0002/T06",
            "reason": "交接记录：清理盘符路径"
          },
          {
            "path": "docs/HANDOFF-REV21.md",
            "owner": "DRW-0002/T06",
            "reason": "交接记录：清理盘符路径"
          },
          {
            "path": "docs/HANDOFF-SUPERVISOR.md",
            "owner": "DRW-0002/T06",
            "reason": "督导交接书：清理盘符路径"
          },
          {
            "path": "docs/HANDOFF.md",
            "owner": "DRW-0002/T06",
            "reason": "交接记录：清理盘符路径"
          },
          {
            "path": "docs/HANDOFF_TWO_MACHINES.md",
            "owner": "DRW-0002/T06",
            "reason": "双机交接：清理盘符路径"
          },
          {
            "path": "docs/KICKOFF_PROMPT.txt",
            "owner": "DRW-0002/T06",
            "reason": "启动提示词：清理盘符路径"
          },
          {
            "path": "docs/M1-CLOSE-BRIEF.md",
            "owner": "DRW-0002/T06",
            "reason": "派工书：清理盘符路径"
          },
          {
            "path": "tests/test_anchor_baseline.py",
            "owner": "DRW-0002/T08",
            "reason": "锚点基线收据：属需求记录侧，不对应代码模块"
          },
          {
            "path": "tests/test_baseline_gate.py",
            "owner": "DRW-0001/T01",
            "reason": "基线用例门禁：横切全仓，不对应单个模块"
          },
          {
            "path": "tests/test_capability_table.py",
            "owner": "DRW-0001/T01",
            "reason": "能力表闭集收据：横切 ledger_core 与码表，不对应单个模块"
          },
          {
            "path": "tests/test_cli_exit.py",
            "owner": "DRW-0001/T06",
            "reason": "入口级退出码收据：四条读账本命令共用，不对应单个模块"
          },
          {
            "path": "tests/test_codes_have_fix.py",
            "owner": "DRW-0001/T01",
            "reason": "PRD 侧码表收据：跨 codes.py 与 prd_checks，不对应单个模块"
          },
          {
            "path": "tests/test_contract_author.py",
            "owner": "DRW-0001/T03",
            "reason": "契约作者派生分类收据：跨模块判定，不对应单个模块"
          },
          {
            "path": "tests/test_contract_checklist.py",
            "owner": "DRW-0002/T04",
            "reason": "注册前八问的入口级收据：横切所有任务，不属模块"
          },
          {
            "path": "tests/test_contract_e2e.py",
            "owner": "DRW-0002/T10",
            "reason": "收口 e2e 收据：串八个入口，不对应单个模块"
          },
          {
            "path": "tests/test_declaration_model.py",
            "owner": "DRW-0002/T01",
            "reason": "AC-77 的收据：判闭集与版本门控，横切 declarations 与 drawing_schema"
          },
          {
            "path": "tests/test_declaration_tightening.py",
            "owner": "DRW-0001/T05",
            "reason": "声明收紧收据：横切 writes/created/modified 三个键"
          },
          {
            "path": "tests/test_gitignore_lock_rule.py",
            "owner": "DRW-0001/T01",
            "reason": "锁文件忽略规则收据：判仓库根配置，不对应模块"
          },
          {
            "path": "tests/test_install_clean_env.py",
            "owner": "DRW-0002/T10",
            "reason": "AC-65 的干净环境收据：临时 venv 跑装配，横切全仓"
          },
          {
            "path": "tests/test_layers.py",
            "owner": "DRW-0001/T01",
            "reason": "分层与导入面收据：横切全部模块，不对应单个模块"
          },
          {
            "path": "tests/test_revision_rewritten.py",
            "owner": "DRW-0001/T03",
            "reason": "重号即拒收据：判注册路径，跨 drawing_schema 与 ledger"
          },
          {
            "path": "tests/test_scope_reverse.py",
            "owner": "DRW-0001/T03",
            "reason": "反向越界收据：逐条判历史提交，属收口任务"
          },
          {
            "path": "tests/test_watermark.py",
            "owner": "DRW-0001/T01",
            "reason": "切段水线收据：判 append 路径，横切 ledger_store 与 ledger_core"
          },
          {
            "path": "docs/PROGRESS.md",
            "owner": "DRW-0002/T01",
            "reason": "进度表是 plan --write 的派生物：本图只由 T01 重生成（writes 声明的目标）"
          },
          {
            "path": "tests/test_declaration_at2.py",
            "owner": "DRW-0002/T01",
            "reason": "AC-77 的 @2 复验收据：把本图块改成 @2 跑 full，横切 declarations 与 drawing"
          },
          {
            "path": "tests/test_check_registry.py",
            "owner": "DRW-0002/T01",
            "reason": "注册门禁默认要求六项检查的收据：横切 drawing 与六个检查器"
          },
          {
            "path": "tests/test_registration_idempotent.py",
            "owner": "DRW-0002/T01",
            "reason": "注册幂等的收据（前后事件数相等）：横切 drawing 与 ledger"
          },
          {
            "path": "tests/test_owner_handover.py",
            "owner": "DRW-0002/T02",
            "reason": "跨图移交的自检收据：读两张真图的机器块与 REGISTRY 注册序"
          },
          {
            "path": "docs/PORTABILITY-EXEMPTIONS.json",
            "owner": "DRW-0002/T06",
            "reason": "盘符字面量冻结清单：由 T06 创建并维护（reason + 到期日）"
          },
          {
            "path": "docs/anchors.baseline.json",
            "owner": "DRW-0002/T08",
            "reason": "锚点基线：由 T08 创建，只能由 sources baseline --write 重写"
          }
        ],
        "created": [
          {
            "path": "tests/fixtures/owners/head.txt",
            "reason": "created 判定的基线路径表"
          },
          {
            "path": "tests/fixtures/owners/owners-sample.json",
            "reason": "OWNERS 表合法样例"
          },
          {
            "path": "tests/fixtures/owners/owners-conflict.json",
            "reason": "OWNERS 同路径两属主冲突样例"
          },
          {
            "path": "tests/fixtures/scope-drift/owned.diff",
            "reason": "改有主路径的 diff（writes/forced 越权反例）"
          },
          {
            "path": "tests/fixtures/scope-drift/unknown-owner.diff",
            "reason": "改无主路径的 diff（E_OWNER_UNKNOWN 反例）"
          },
          {
            "path": "tests/fixtures/scope-drift/created.diff",
            "reason": "改基线里不存在的路径（created 正例）"
          },
          {
            "path": "tests/fixtures/owners/owner-conflict.md",
            "reason": "源图级属主冲突的坏图（W-22 从注册口进入）"
          },
          {
            "path": "tests/fixtures/owners/illegal-writes.md",
            "reason": "带非法 writes 声明的坏图（W-11/C-05 的输入）"
          },
          {
            "path": "tests/test_owner_handover.py",
            "reason": "两图注册序 + 移交表的自检收据"
          }
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "none",
          "input_hash": "diff 文本、基线路径表、图纸机器块与 OWNERS 表的 sha256"
        },
        "error_taxonomy": [
          "input",
          "conflict",
          "not_found"
        ],
        "contracts": [
          {
            "name": "codist/owners",
            "version": "1",
            "breaking": false
          }
        ],
        "decision_refs": [
          "DEC-01",
          "DEC-04",
          "DEC-07",
          "DEC-13",
          "DEC-20"
        ]
      }
    },
    {
      "task_id": "T03",
      "title": "裁决留痕：五段记录",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/decision.py",
          "shape": "五段记录 gap / options / decision / owner / revisit，id 形如 DEC-01；check() 逐段判空与形状，缺段报 E_DECISION_INCOMPLETE；注册时每个未覆盖缺口必须被 decision_refs 指到，否则 E_DECISION_MISSING",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "decision",
            "reason": "五段记录校验与不可变的实现归宿"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "记录的不可变与单向状态",
          "shape": "同一 DEC id 不得改写 decision 段，状态单向 proposed→decided→done；评审只能引用或反驳，重开同一 gap 报 E_DECISION_REOPENED；本图 28 条记录同时是机制的示范",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "decision",
            "reason": "单向状态与重开判定归 decision"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_decision_record.py 与缺段夹具",
          "shape": "AC-79 收据：缺段拒、无记录拒、引用放行、改写 decision 段拒、同一 gap 第二次裁决拒；夹具 tests/fixtures/declarations/decision-incomplete.md 只缺 owner 一段",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "收据测试与缺段夹具；单文件归宿见 D-04"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_decision_record.py",
          "shape": "五段记录、引用与不可变的收据",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "既有 M1 收据测试，被 T03 C-01 与 T10 C-13 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "五段缺一即拒；没有记录时报 E_DECISION_MISSING；引用已有记录放行；改写 decision 段与重开同一 gap 各自被拒"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "本图 28 条记录全部通过 check；复跑本图校验事件数 +0（该 rev 已注册）；首次注册 +1 在隔离夹具里另证"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "list 阶段不要求决策记录（确认前自检仍便宜），退出 0 且不写产物"
        }
      ],
      "must_not": [
        "不得把裁决记录写成注释或 review.md 里的段落：必须是五段结构",
        "不得让新记录静默改写旧记录的 decision 段",
        "不得在 list 阶段写任何产物"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现记录校验与引用规则，跑 AC-79 的收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_decision_record",
            "expect_exit": 0
          },
          "do": "实现记录校验与引用规则，跑 AC-79 的收据",
          "intent": "green",
          "expect": "tests.test_decision_record 全绿：五段缺一拒、无记录拒、改写 decision 与重开同 gap 各拒（AC-79）"
        },
        {
          "n": 2,
          "action": "本图 28 条记录过注册口（在临时副本里跑）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "本图 28 条记录过注册口（在临时副本里跑）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0002.md 退出 0：28 条记录逐条过 check（AC-79）"
        },
        {
          "n": 3,
          "action": "确认前自检不因缺记录而变贵",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "确认前自检不因缺记录而变贵",
          "intent": "green",
          "expect": "drawing check --stage list drawings/DRW-0002.md 退出 0，list 阶段不要求决策记录（AC-79）"
        },
        {
          "n": 4,
          "action": "两张合同的收据一起绿",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_declaration_model tests.test_decision_record",
            "expect_exit": 0
          },
          "do": "两张合同的收据一起绿",
          "intent": "green",
          "expect": "tests.test_declaration_model 与 tests.test_decision_record 全绿（AC-77/AC-79）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04"
        ],
        "fail": [
          "C-01 通过但缺 owner 也能过（只判了非空字符串）",
          "C-02 通过但记录只是自由文本、没有五段",
          "C-03 退出 2：list 阶段把注册门禁也跑了"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-61"
        ],
        "ac_refs": [
          "AC-79"
        ]
      },
      "touches": [
        "errors",
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "decision#check"
        ],
        "created": [
          {
            "path": "tests/fixtures/declarations/decision-incomplete.md",
            "reason": "五段缺一段（owner）的反例夹具"
          }
        ],
        "error_taxonomy": [
          "input",
          "conflict",
          "not_found"
        ],
        "contracts": [
          {
            "name": "codist/decision",
            "version": "1",
            "breaking": false
          }
        ],
        "decisions": [
          {
            "id": "DEC-01",
            "gap": "跨图属主：4 个符号、6 个模块、4 条入口命令与 0001 rev23 重叠；rev8 用“符号级写权”但 T02 D-01 仍写“或 authority_of 符号”，按 AC-78 会让 rev24 重新取得写权",
            "options": "①等 0001 rev24 先改 ②本图接管被改符号、rev24 照表让出 ③声明双属主",
            "decision": "按 AC-78 rev11：写权 = 模块 path_prefix 且本图 modules 声明；authority_of 只是引用，不授予写权。rev24 的六个符号只留在它自己的 authority_of 里作 wiring 端点、删掉 6 个模块声明，因此无写权，也不需要 resolution_by（那是 REQ-58/M2 的字段）。整条链一起移交：EP-01/02/03/06 与 W-01/02/03/04/05/06/07/10/12/13/14/15/16/18/20/21 的 to/created_by 在 rev24 逐条改成本图的符号",
            "owner": "supervisor",
            "revisit": "rev24 注册时逐项核对两图交集为空"
          },
          {
            "id": "DEC-02",
            "gap": "码表规模：rev9 写死 48 个；AC-35 的收据还要读 reqdiscuss/**，而它在 forbidden 里",
            "options": "①不新增码 ②升 PRD 把规模改成由代码常量决定 ③图纸里改 AC 口径",
            "decision": "②：rev10 已改为「规模由代码单一闭集常量决定、PRD 不写字面量」；本图一次预登记终态码（每个带 fix 与归属），文档移到 docs/DRAWING-CODES.md，计数从常量派生；测试文件改读该文档、不再硬编码 48",
            "owner": "supervisor",
            "revisit": "终态码表登记后由 T01 的收据锁死"
          },
          {
            "id": "DEC-03",
            "gap": "自举：本图在 @1 下用 owners/decisions/checklist 三个新键，@2 的新校验器从未验过本图；负例夹具也没写 @2",
            "options": "①全局强制闭集、rev24 才能注册 ②版本门控 + 本图以 @2 复验 ③手改常量到 @2",
            "decision": "版本门控 + 隔离副本复验：@1 只读兼容、不判闭集；新注册必须 @2；本图块在 T01 C-04 里由测试读进内存、schema 改 @2、写临时目录后跑 full（不改已登记字节）。门禁只对首次注册生效：已注册 = 有效账本链里有同 (drawing_id, revision) 且 hash 匹配的 drawing.validated 事件（REGISTRY 只是索引，冲突报 E_REGISTRY_MISMATCH）；本图 rev1…rev14（含本稿） 都有事件，是账本事实，不是豁免。顺序是 rev14 先注册、T01 后交付门禁；若这个顺序颠倒，rev14 会被判成未登记的新首次注册、按 @1 块被拒（E_CHECK_MISSING）",
            "owner": "supervisor",
            "revisit": "rev24 注册时确认新块是 @2 且闭集生效"
          },
          {
            "id": "DEC-04",
            "gap": "OWNERS 的覆盖范围与数字口径：rev5 写 33→23/10，与实测不符",
            "options": "①只登记入口级测试与文档 ②覆盖全部测试文件 ③按规则②派生、表只补派生不到的",
            "decision": "③：仓内实测 51 个测试模块（33 既有 + 18 本图新增）→ 31 个按规则②派生、20 个进表；另 9 份文档 + 3 份新文档 + docs/PROGRESS.md，表共 33 条；夹具走 created 不进表；数字由测试从集合派生",
            "owner": "supervisor",
            "revisit": "M2 首图注册时复核（到期 2026-11-06）"
          },
          {
            "id": "DEC-05",
            "gap": "被跟踪文件里的盘符路径让 portability --all 必红；.tmp-secret.txt 已由 operator 在 fb5b8eb 删除（未跟踪、未入历史）",
            "options": "①全部清理 ②文档清理、代码与夹具冻结 ③全部冻结",
            "decision": "②：实测数字由收据在运行时重算并打印（复核时 21 个被跟踪文件 / 100 处，正则 [A-Za-z]:[\\\\/]）；dispatch/** 与 reqdiscuss/** 从 --all 的文件集显式排除；文档类清理、代码/夹具类冻结并登记 docs/PORTABILITY-EXEMPTIONS.json（reason + 到期 2026-11-06）；.tmp-secret.txt 的删除已完成，轮换仍需 operator 在仓库外做并留收据（M1 收口阻塞条件）",
            "owner": "operator",
            "revisit": "轮换确认后追加 done（到期 2026-11-06）"
          },
          {
            "id": "DEC-06",
            "gap": "AC-65 要在不设 PYTHONPATH 的干净环境跑通，rev5 只在副本里自证、没验真仓库",
            "options": "①本图造 venv 真跑 ②推给验收轮 ③只判谓词",
            "decision": "①：T10 的 C-16 两段——真仓库跑字面 plan --check；临时副本里建 venv（--system-site-packages）、pip install -e . --no-build-isolation、清空 PYTHONPATH、先 plan --write 再 plan --check；谓词收据降为辅助证据",
            "owner": "supervisor",
            "revisit": "T10 验收轮（到期 2026-11-06）"
          },
          {
            "id": "DEC-07",
            "gap": "18 个模块 > REQ-27 的 15；派生并集 23、仓库实际 33；rev5 的例外只按 18 登记、到期日写成「rev24 注册时」不可证",
            "options": "①合并到 ≤15 ②按模块族计 ③按 rev10 的例外路径登记",
            "decision": "③：owner=supervisor、到期日 2026-11-06、capability_ref=M1-CLOSE-2026-10-23#DRW-0002、理由=新增模块各有独立变更理由、合并会制造第二个环境判定点；例外按并集 23 登记（18 是本图声明数、23 是派生并集、33 是仓库文件数）；scope_drift.py 先拆到 ≤400、T02 净增 0",
            "owner": "supervisor",
            "revisit": "2026-11-06（到期日）"
          },
          {
            "id": "DEC-08",
            "gap": "干跑门禁的适用范围与顺序：rev5 的 dry-run 记录对象是 rev2/rev3，签的却是 rev5",
            "options": "①每次校验都判 ②只对新 revision 首次注册判 ③按时间戳比较",
            "decision": "②：干跑记录先于 confirmation.at 写出，且对象必须是本次签署的那一稿（本图 rev6 的 dry-run.md 已按 rev6 重写）；门禁只对新 revision 首次注册判；dry-run.md 不是任务产物",
            "owner": "supervisor",
            "revisit": "rev24 注册时"
          },
          {
            "id": "DEC-09",
            "gap": "REQ-59/AC-75 属 M2，rev1 曾跨里程碑钉入",
            "options": "①留在本图 ②整条移出、凭据探测随 REQ-59 归 DRW-0003",
            "decision": "②：REQ-59/AC-75 从 scope、T06、wiring、traces 全部移出；doctor 只交 REQ-05 的逐项判定与 set/unset；shape_bad 与按记录键的三态判定归 DRW-0003；U-14 已裁决，不重开",
            "owner": "supervisor",
            "revisit": "DRW-0003 起草时"
          },
          {
            "id": "DEC-10",
            "gap": "M1 与 M2 的收口死锁：milestone.closed 由 REQ-56（M2 的 DRW-0003）写，而 M2 的 after 是 M1；豁免没有夹具",
            "options": "①0003 提前、给收口器引导期例外 ②M1 用派生谓词收口 ③operator.override 先关 M1",
            "decision": "①：DRW-0003 在 M1 的 L0/L1 全绿后即可注册/开工，after:[M1] 保留；E_MILESTONE_NOT_READY 对 0003 这一类收口器图在 M1 写 milestone.closed 前不判，夹具 close-bootstrap/ 实测放行；豁免只对 0003 一张，到期=M1 收口",
            "owner": "supervisor",
            "revisit": "M1 收口时"
          },
          {
            "id": "DEC-11",
            "gap": "AC-29 的 milestones propose --prd 实跑退 2，而 milestones.py 归 0001 的 T06；rev5 没写 rev24 要把 AC-29 认领进 scope",
            "options": "①本图加任务接管 milestones#main ②AC-29 移交 rev24 并写明认领要求",
            "decision": "②：AC-29 移交 rev24——本图不认领、不碰 milestones.py；rev24 必须把 AC-29 写进它的 scope.ac_refs、某个任务的 traces.ac_refs 与某个任务，并给 propose 加 --prd 后复跑；M1 的 L0 在 rev24 注册后补齐（当前 40/41）",
            "owner": "supervisor",
            "revisit": "rev24 注册时"
          },
          {
            "id": "DEC-12",
            "gap": "AC-02 是 manual（删快照后启动督导跑一个 tick），而 codist.supervisor 要到 M5 才存在",
            "options": "①defer 到 M5 ②拆成机器半 + 人工记录 ③只写 plan",
            "decision": "②：机器半由 T09 交付（缓存等价，见 DEC-17）；AC-02 本体是 manual、判据依赖 M5 的督导，由督导在收口时写进 docs/closure/M1.json 的 ac_deferred[]（ac_id=AC-02、owner=supervisor、due_milestone=M5、destination=M5 的督导落点）；本图任何任务都不创建该文件、也不声称 AC-02 已验证；manual.jsonl 保持 status=open 就是未验证",
            "owner": "supervisor",
            "revisit": "M1 收口轮"
          },
          {
            "id": "DEC-13",
            "gap": "属主规则跨图不落地：6 个模块两图各有任务；“最新注册胜出”会让 rev24 夺回模块；此前还用 resolution_by 表达双属主，而它属 REQ-58/M2 且不在 21 键闭集里",
            "options": "①按并集判、等 rev24 ②给 owner_of 加 drawing_id 作用域 ③每图各存一份表",
            "decision": "写权判定只认“模块声明 + path_prefix”（AC-78 rev11）：①显式移交表（DEC-01）定模块归属 → ②本图 modules 里声明该模块 → ③两图都声明同一模块 → E_OWNER_DUPLICATE；都不声明 → 规则⑥ E_OWNER_UNKNOWN。authority_of 与 wiring 只是引用，不产生第二条属主；整条入口链（EP 的 created_by + wiring）随模块一起移交，不需要 resolution_by。T02 C-08 自检：两图注册序成立、6 模块写权解析到 0002，且模拟 rev24 删模块只留符号后仍归 0002",
            "owner": "supervisor",
            "revisit": "rev24 注册时（届时 0001 让出，交集清零）"
          },
          {
            "id": "DEC-14",
            "gap": "注册链把后置检查器塞给 T01：T02–T09 只依赖 T01，却要让 T01 的 drawing.py 调它们；W-06/W-22 又借别的入口证明注册口",
            "options": "①显式注册表 + 延迟导入 ②把全链接线放到 T10 ③重排依赖",
            "decision": "①：drawing.py 按 CHECK_MODULES 六项延迟导入；门禁只对首次注册生效（已注册 = 账本事件；无事件才要求 @2 + 六项齐全，缺一项退 2 报 E_CHECK_MISSING）；--require-checks 不看注册表、任何 full 带旗标都要求六项齐全；T01 C-10 断言五条；W-06 的负例是 milestone-not-ready.md（E_MILESTONE_NOT_READY，退 2），UNKNOWN 由 T05 的 unknown 夹具证明",
            "owner": "supervisor",
            "revisit": "T10 收口时"
          },
          {
            "id": "DEC-15",
            "gap": "docs/PROGRESS.md 是 tracked 文件、注册后即过期，T01/T04/T06 的全量 discover 会因此必红（当前 446 条 1 失败）",
            "options": "①把 PROGRESS 重生成提前到 T01 ②把 discover 移到 T10 之后 ③收窄中间任务的收据",
            "decision": "①+③：docs/PROGRESS.md 属主 T01（OWNERS + writes）；T10 的第一条 C 是真仓库 plan --write、第二条是 plan --check，且 plan --check 必须在 T10 被接受之前绿（顺序不再颠倒）；generated 不是路径写权：属主仍是 T01，任何任务都可以用命令重生成（T10 用 generated 声明），非属主 generated 放行、非属主 writes 拒绝，两条反例进 T02 的收据；T04/T06 的收据收窄到本任务模块",
            "owner": "supervisor",
            "revisit": "T10 收口时"
          },
          {
            "id": "DEC-16",
            "gap": "10 条 manual AC 没有人工记录；dispatch/M1 不存在；T04 只定义格式、不建文件",
            "options": "①只定义格式 ②建文件并逐条列出待填 ③defer",
            "decision": "②：T04 created dispatch/M1/manual.jsonl，12 条（本图 10 条 + 0001 的 AC-05/07），字段 ac_id/owner/due/by/at/evidence/status，status=open 即未验证，缺字段或 due 过期即拒；by/at/evidence 由督导在 M1 收口轮填",
            "owner": "supervisor",
            "revisit": "M1 收口轮（到期 2026-11-06）"
          },
          {
            "id": "DEC-17",
            "gap": "AC-02 原文要“删 ledger/snapshot.json 后启动督导跑一个 tick”，而 snapshot 无实现、codist.supervisor 要到 M5",
            "options": "①改指真实缓存 ledger/HEAD.json 并保留人工半 ②真实现 snapshot ③deferred 四段",
            "decision": "①+②：机器半改指真实缓存 HEAD（删/改坏后读面等价、不追加事件），但**不声称 AC-02 已验证**；AC-02 是 manual、判据依赖 M5 的督导，由督导在收口时写进 docs/closure/M1.json 的 ac_deferred[]（due_milestone=M5、destination=M5 的督导落点），本图任何任务都不创建该文件；manual.jsonl 保持 open",
            "owner": "supervisor",
            "revisit": "M1 收口轮"
          },
          {
            "id": "DEC-18",
            "gap": "REQ-03 的 capability.denied 留痕：0001 明说没做，本图也不做；AC-05 却要求拒绝本身留痕",
            "options": "①本图补 ②移交 rev24 ③记欠账",
            "decision": "②：移交 rev24——新增实现、一条可复跑收据、以及 AC-05 的人工判定记录；在那之前 AC-05 不能凭「记欠账」宣称完成；本图只在 DEC 与 manual.jsonl 里点名",
            "owner": "supervisor",
            "revisit": "rev24 注册时（到期 2026-11-06）"
          },
          {
            "id": "DEC-19",
            "gap": "AC-30/AC-62 的字面 verify 是旧门（milestones check，实测 0），而新门在 prd_revision#check_milestone，L1 复跑旧命令不会碰到新门",
            "options": "①本图只证明旧门并写明 ②改 PRD 的 AC 命令 ③两套都留",
            "decision": "①：AC-30/62 的收据只证明旧门通过；新门的收据是 prd_revision scan 与 drawing check（early/unknown/close-bootstrap 三个夹具）；要改 AC 的字面命令必须 operator 走 PRD rev12，本图不改 PRD",
            "owner": "supervisor",
            "revisit": "PRD rev12（若 operator 决定改 AC）"
          },
          {
            "id": "DEC-20",
            "gap": "OWNERS.json 被规则④定为校验器产物，却没有物化时机与写者；T02 把它列为交付物但没有任何 C 让它落盘",
            "options": "①T02 写并把它从规则④移出 ②校验器在 full check 时物化 ③不落盘、只存内存",
            "decision": "②：由任何一次 full check 物化——同内容不重写；内容变化时先校验（表结构、单属主、reason 必填）再原子替换（临时文件 + rename）；T02 只实现逻辑与表内容，C-07 负责让它在仓库里落盘",
            "owner": "supervisor",
            "revisit": "T02 验收时"
          },
          {
            "id": "DEC-21",
            "gap": "AC-61 要 baseline 任务走 completed→reviewing→accepted 的完整状态链；本图只交了 kind 闭集与 must_not 的静态两半，没有运行证据",
            "options": "①在 T07 造状态机证据 ②deferred 四段 ③用 manual 记录替代",
            "decision": "②：AC-61 是 manual、判据依赖 M3 的任务状态链；由督导在收口时写进 docs/closure/M1.json 的 ac_deferred[]（ac_id=AC-61、owner=supervisor、due_milestone=M3、destination=M3 的施工闭环），本图任何任务都不创建该文件、也不声称已验证；T07 的静态两半（kind 闭集 + must_not）不替代状态链",
            "owner": "supervisor",
            "revisit": "M3 任务状态机落地后（到期 2026-11-06）"
          },
          {
            "id": "DEC-22",
            "gap": "干净副本里 12 条测试失败（test_contract_author ×8、test_declaration_tightening、test_gitignore_lock_rule ×2、test_cli_exit）：它们依赖 .git 或未跟踪状态",
            "options": "①本图修 ②并入 DEC-15 ③单独立一条交接",
            "decision": "③：单独立交接——owner=supervisor、到期=rev24 注册时、destination=rev24 的任务（改成吃固定夹具或不依赖 .git）；rev24 重钉 PRD rev11；本图不修这些测试",
            "owner": "supervisor",
            "revisit": "rev24 注册时"
          },
          {
            "id": "DEC-23",
            "gap": "八问与字段认领的适用面没定：整张图没有 checklist 也通过；字段认领可被本图用 contracts 声明关掉（G-29）",
            "options": "①只在 @2 图强制八问与字段认领 ②所有图强制 ③保持现状",
            "decision": "①：新建 @2 图（含本图 rev15）必须至少有一套覆盖全图的八问，字段认领必须开、`contracts` 开关删除；@1 只读兼容图不判。判据落在 checklist 的注册口，实现归 rev16 的判定器补齐轮",
            "owner": "supervisor",
            "revisit": "rev16 判定器补齐轮（到期 2026-11-15）"
          },
          {
            "id": "DEC-24",
            "gap": "AC-79「没有记录时注册被拒」在 @2 图上仍无机器判据：原计划“交八问兜住”不成立（G-31）",
            "options": "①靠八问回答 ②注册口加“每条 proposed 缺口都必须有 decision_refs 且五段齐全” ③记 deferred",
            "decision": "②：注册口对每条 proposed 缺口判 decision_refs 与五段完整性；缺口的输入源 = 任务 `declarations.checklist` 里答“否”的项 + 评审文件 `## p1`/`## p2` 列表。缺口与记录一起遗漏时没有对象可判，这一段登记 G-41，归 rev16 定义稳定 id；本图不声称 AC-79 已验证",
            "owner": "supervisor",
            "revisit": "rev16 判定器补齐轮（到期 2026-11-15）"
          },
          {
            "id": "DEC-25",
            "gap": "prd_revision 的三处输入完整性缺口：changed_refs 只比 statement / criterion+verify（交换 acceptance 归属、改 origin/source_refs 不算变更，G-33）；scan 在 scope.req_refs=[]、缺 prd.hash、缺块内 drawing_id 时仍 pass（G-34）；plan 的 id 只查非空、after 允许重复（G-35）",
            "options": "①逐条补判据 ②保持现状只记风险 ③收窄 scan 覆盖面",
            "decision": "①：changed_refs 比 REQ 的 statement/acceptance/origin/source_refs 与 AC 的 criterion/verify（不忽略任何字段）；scan 三种缺输入分别报 E_SCAN_NO_REQ_REFS / E_SCAN_NO_PRD_HASH / E_SCAN_NO_DRAWING_ID（rev16 入码表）；plan id 复用 milestones 的里程碑 id 形状（M + 数字）、after 去重后比。实现归 rev16，本图把口径写死",
            "owner": "supervisor",
            "revisit": "rev16 判定器补齐轮（到期 2026-11-15）"
          },
          {
            "id": "DEC-26",
            "gap": "T05 的“钉最新已确认 PRD”只在 block.revision 大于该图 registry 最大 revision 时判；首次注册的新图不判（G-32）",
            "options": "①首版也强制钉最新 ②维持收窄 ③按图 kind 区分",
            "decision": "①：一律要求新 revision（含首版）钉最新已确认 PRD；45 份合成夹具的适配归 rev16 实现时一起做，不新开“按图豁免”白名单（原引 DEC-21 有误，已删）",
            "owner": "supervisor",
            "revisit": "rev16 判定器补齐轮（到期 2026-11-15）"
          },
          {
            "id": "DEC-27",
            "gap": "`drawing_checks._portable` 的盘符正则没有左边界：含 `scheme://` 的合法命令被判 E_CMD_NOT_PORTABLE（G-37）",
            "options": "①给 `_portable` 加左边界 `(?<![A-Za-z0-9_])` ②改文档迁就规则 ③不动",
            "decision": "①：`_portable` 与 portability 用同一左边界，URL 放行、真盘符仍拒；实现归 rev16（T01 范畴），在此之前文档保持原句“`drawing check` 的命令不许出现 `http://`”，不许为过门禁改事实",
            "owner": "supervisor",
            "revisit": "rev16（到期 2026-11-15）"
          },
          {
            "id": "DEC-28",
            "gap": "`dispatch/**` 里被续改的既有文件（收据追加、派工回填、评审记录、干跑记录）没有属主派生：self-audit 每轮都报 `E_OWNER_UNKNOWN` / `E_SCOPE_DRIFT`，只能用“裁决授权 + 单独点名”兜（R15-12）",
            "options": "①`dispatch/**` 整目录不进属主判定 ②给 `dispatch/**` 定属主表 ③维持现状逐条点名",
            "decision": "①（改为派生属主，不再排除整目录）：`dispatch/<drawing_id>/<task_id>/**` 归该任务；`dispatch/<drawing_id>/{review-*,dry-run.md}` 归 supervisor；`dispatch/<drawing_id>/dispatch.md` 归 supervisor。收据续改因此有属主、可判定，AC-78“任意被改路径都要有属主”不被破坏；实现归 rev16",
            "owner": "supervisor",
            "revisit": "rev16 判定器补齐轮（到期 2026-11-15）"
          }
        ],
        "decision_refs": [
          "DEC-01",
          "DEC-20"
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "字段认领与注册前八问",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/checklist.py",
          "shape": "八问固定位置：属主、错误码、顺序、幂等、锁、配置、确定性、证据；每问答案必须指到一条 REQ/AC 或一条 DEC，缺项报 E_CHECKLIST_MISSING，指不到报 E_CHECKLIST_DANGLING",
          "req_refs": [
            "REQ-42",
            "REQ-49",
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "checklist",
            "reason": "注册前八问与字段认领的实现归宿"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "字段认领与谓词闭集",
          "shape": "每个必填字段至少一条 REQ 认领（E_FIELD_NO_REQUIREMENT）；intent 闭集 red/green，red 必须带 expect；prerequisite 闭集 prd_registered/task_accepted/milestone_confirmed/package_installed，参数按对象 id 校验，谓词外报 E_PREREQUISITE_UNKNOWN",
          "req_refs": [
            "REQ-42",
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "checklist",
            "reason": "intent 闭集与 prerequisite 谓词归 checklist"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "dispatch/M1/manual.jsonl（本图创建的实体文件）",
          "shape": "12 条待填：本图 10 条 manual AC（AC-02/33/34/37/54/57/58/59/60/61）+ 0001 的 AC-05/07；字段 ac_id/owner/due/by/at/evidence/status，status=open 即未验证；缺字段或 due 过期即拒；本任务只建文件与校验格式，by/at/evidence 由督导在 M1 收口轮填（DEC-16）",
          "req_refs": [
            "REQ-42",
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "manual.jsonl 是本图创建的实体收据"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_contract_checklist.py 与两份夹具",
          "shape": "AC-80/AC-58/AC-65 收据：八问缺项与指不到、字段无认领、intent=yellow、prerequisite=task_blocked 四个反例，加 package_installed 真/假两态与 manual.jsonl 缺记录判定；夹具 missing-question.md、dangling-decision.md",
          "req_refs": [
            "REQ-42",
            "REQ-49",
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "收据测试与两份夹具；单文件归宿见 D-05"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_contract_checklist.py",
          "shape": "八问、字段认领、谓词闭集与 manual 记录形状",
          "req_refs": [
            "REQ-42"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "既有 M1 收据测试，被 T04 C-01 与 T10 C-13 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "八问缺项报 E_CHECKLIST_MISSING；答案指到不存在的 DEC 报 E_CHECKLIST_DANGLING；本图八问全过；manual.jsonl 缺文件时判未验证"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-01",
          "assert": "字段无 REQ 认领、intent=yellow、prerequisite=task_blocked 三个反例各自被拒"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-04",
          "assert": "package_installed 真/假两态被正确判；manual.jsonl 缺文件时判未验证"
        }
      ],
      "must_not": [
        "不得把八问做成「非空即可」：每问必须指到 REQ/AC 或 DEC",
        "不得替督导填人工判定内容",
        "不得让 prerequisite 继续是自由字符串",
        "不得把 intent 的闭集放宽到「任意非空」"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现八问、字段认领、谓词闭集与 manual 记录形状，跑 AC-80 的收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_contract_checklist",
            "expect_exit": 0
          },
          "do": "实现八问、字段认领、谓词闭集与 manual 记录形状，跑 AC-80 的收据",
          "intent": "green",
          "expect": "tests.test_contract_checklist 全绿：八问缺项/悬空、字段无 REQ、intent=yellow、prerequisite=task_blocked 各拒（AC-58/AC-80）"
        },
        {
          "n": 2,
          "action": "本图按八问注册（在临时副本里跑）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "本图按八问注册（在临时副本里跑）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0002.md 退出 0：本图八问逐条有指到（AC-58）"
        },
        {
          "n": 3,
          "action": "字段认领与确认面的既有收据仍绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_drawing_contract",
            "expect_exit": 0
          },
          "do": "字段认领与确认面的既有收据仍绿",
          "intent": "green",
          "expect": "tests.test_drawing_contract 全绿：字段认领与确认面（AC-58）"
        },
        {
          "n": 4,
          "action": "八问与合同面的收据一起绿（收窄到本任务相关模块）",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_contract_checklist tests.test_drawing_contract",
            "expect_exit": 0
          },
          "do": "八问与合同面的收据一起绿（收窄到本任务相关模块）",
          "intent": "green",
          "expect": "tests.test_contract_checklist 与 tests.test_drawing_contract 全绿（AC-58/AC-80）"
        },
        {
          "n": 5,
          "action": "执行 AC-65 的验收命令：plan --check 证明进度表与已注册事实一致",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.plan --check",
            "expect_exit": 0
          },
          "do": "执行 AC-65 的验收命令：plan --check 证明进度表与已注册事实一致",
          "intent": "green",
          "expect": "`{python} -m codist.plan --check` 退出 0（AC-65）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05"
        ],
        "fail": [
          "C-01 通过但八问只判非空",
          "C-02 通过但本图的 checklist 是散文、机器块里没有落点",
          "C-04 出现改动前就通过、改动后失败的用例"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-42",
          "REQ-49",
          "REQ-61"
        ],
        "ac_refs": [
          "AC-58",
          "AC-65",
          "AC-80"
        ]
      },
      "touches": [
        "errors",
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "checklist#check"
        ],
        "created": [
          {
            "path": "tests/fixtures/declarations/missing-question.md",
            "reason": "八问缺一项的反例夹具"
          },
          {
            "path": "tests/fixtures/declarations/dangling-decision.md",
            "reason": "答案指到不存在的 DEC 号的反例夹具"
          },
          {
            "path": "dispatch/M1/manual.jsonl",
            "reason": "12 条 manual AC 的人工判定记录（T04 建文件，督导填判定）"
          },
          {
            "path": "tests/test_contract_checklist.py",
            "reason": "AC-80/AC-58/AC-65 的收据（可独立创建）"
          }
        ],
        "error_taxonomy": [
          "input",
          "not_found",
          "system"
        ],
        "contracts": [
          {
            "name": "codist/checklist",
            "version": "1",
            "breaking": false
          }
        ],
        "checklist": [
          {
            "q": "属主",
            "ref": "AC-78 / DEC-01"
          },
          {
            "q": "错误码",
            "ref": "AC-77 / AC-79 / AC-80 / DEC-02"
          },
          {
            "q": "顺序",
            "ref": "AC-78 / DEC-01"
          },
          {
            "q": "幂等",
            "ref": "AC-78 / DEC-03"
          },
          {
            "q": "锁",
            "ref": "AC-77 / DEC-01"
          },
          {
            "q": "配置",
            "ref": "AC-08 / DEC-09"
          },
          {
            "q": "确定性",
            "ref": "AC-80 / AC-78"
          },
          {
            "q": "证据",
            "ref": "AC-77 / AC-78 / AC-79 / AC-80 / DEC-06"
          }
        ],
        "decision_refs": [
          "DEC-02",
          "DEC-06",
          "DEC-12",
          "DEC-16"
        ]
      }
    },
    {
      "task_id": "T05",
      "title": "PRD 升版不追溯与失效求交",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/prd_revision.py",
          "shape": "已注册图钉旧版仍按旧版校验（读 prd/<id>.rev<n>.json），新 revision 必须钉最新已注册版本；changed_refs(old,new) 给 REQ/AC 差集，stale(scope,changed) 非空即失效；结果按图 id 排序",
          "req_refs": [
            "REQ-37"
          ],
          "infrastructure": {
            "owner": "prd_revision",
            "reason": "版本绑定、失效求交的实现归宿"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "里程碑门与收口器引导期",
          "shape": "check_milestone 读 docs/plan.milestones.json：milestone 必须在已确认划分里（E_MILESTONE_UNKNOWN）；前置里程碑未收口报 E_MILESTONE_NOT_READY，唯一例外是 DRW-0003 这一类收口器图（DEC-10），豁免表写死在代码里且只对 0003",
          "req_refs": [
            "REQ-20",
            "REQ-46"
          ],
          "infrastructure": {
            "owner": "prd_revision",
            "reason": "里程碑门与引导期例外归 prd_revision"
          }
        },
        {
          "id": "D-03",
          "kind": "command",
          "name": "codist.prd_revision scan",
          "shape": "[--root PATH] 只读：打印失效图与未就绪里程碑；全绿退出 0，有失效或未就绪退出 2，输入缺失退出 3；不写账本、不改 plan.milestones.json",
          "req_refs": [
            "REQ-37"
          ],
          "infrastructure": {
            "owner": "prd_revision",
            "reason": "scan 命令面归 prd_revision"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_prd_revision.py 与四份夹具",
          "shape": "AC-54/AC-30/AC-62 收据：旧图钉旧版通过、新 revision 钉旧版被拒、scope 求交给出失效清单、未就绪/未知里程碑各自被拒、引导期例外只放 close-bootstrap；夹具 stale/、early/、unknown/、close-bootstrap/（DRW-0003 那一类）",
          "req_refs": [
            "REQ-20",
            "REQ-37",
            "REQ-46"
          ],
          "infrastructure": {
            "owner": "T05",
            "reason": "收据测试与四份夹具；单文件归宿见 D-05"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_prd_revision.py",
          "shape": "版本绑定、失效求交、里程碑门与引导期例外",
          "req_refs": [
            "REQ-37"
          ],
          "infrastructure": {
            "owner": "T05",
            "reason": "既有 M1 收据测试，被 T05 C-01 与 T10 C-14 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "钉旧版的已注册图仍通过（不报 E_PRD_HASH_MISMATCH）；新 revision 钉旧版被拒；这一对断言同时成立"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "真实仓库上 scan 退出 0：没有因 rev11 失效的图，也没有未就绪的 M1 里程碑"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "stale 夹具退出 2 且点名失效图（scope 与变更集求交非空）"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-04",
          "assert": "early 夹具退出 2 且首行 E_MILESTONE_NOT_READY"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-05",
          "assert": "unknown 夹具退出 2 且首行 E_MILESTONE_UNKNOWN"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-06",
          "assert": "close-bootstrap 退出 0（例外只放 0003 这一类）；AC-30/62 的字面 verify 只证旧门（DEC-19）"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-07",
          "assert": "本图在里程碑门下退 0：drawing check 通过，说明本稿的 M1 入口未被新门误挡"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-08",
          "assert": "milestones check 退出 0：已确认划分的形状与 M1 前置满足（AC-30/62 的字面门）"
        }
      ],
      "must_not": [
        "不得要求磁盘上的 PRD 与旧图是同一版：旧图读它钉的那版产物",
        "不得重算历史哈希或改写历史注册产物",
        "不得手改 docs/plan.milestones.json：它只能由 confirm 写",
        "不得让引导期例外扩散到 0003 之外的图"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现版本绑定、求交与里程碑门，跑 AC-54 的收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_prd_revision",
            "expect_exit": 0
          },
          "do": "实现版本绑定、求交与里程碑门，跑 AC-54 的收据",
          "intent": "green",
          "expect": "tests.test_prd_revision 全绿：旧图钉旧版过、新 rev 钉旧版拒、scope 求交、里程碑门与引导期例外（AC-30/AC-54/AC-62）"
        },
        {
          "n": 2,
          "action": "在真实仓库上跑一次只读扫描",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.prd_revision scan",
            "expect_exit": 0
          },
          "do": "在真实仓库上跑一次只读扫描",
          "intent": "green",
          "expect": "`{python} -m codist.prd_revision scan --root .` 退出 0：无失效图、无未就绪里程碑（AC-54）"
        },
        {
          "n": 3,
          "action": "跑 stale 夹具负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_PRD_HASH_MISMATCH') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑 stale 夹具负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale` 退出 2 且 stdout 首行是 `E_PRD_HASH_MISMATCH`（AC-54）"
        },
        {
          "n": 4,
          "action": "跑 early 夹具负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/early 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_MILESTONE_NOT_READY') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑 early 夹具负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/early` 退出 2 且 stdout 首行是 `E_MILESTONE_NOT_READY`（AC-30）"
        },
        {
          "n": 5,
          "action": "跑 unknown 夹具负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_MILESTONE_UNKNOWN') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑 unknown 夹具负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown` 退出 2 且 stdout 首行是 `E_MILESTONE_UNKNOWN`（AC-62）"
        },
        {
          "n": 6,
          "action": "拿收口器夹具验引导期例外放行",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/close-bootstrap",
            "expect_exit": 0
          },
          "do": "拿收口器夹具验引导期例外放行",
          "intent": "green",
          "expect": "`{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/close-bootstrap` 退出 0，例外只放 DRW-0003（AC-62/DEC-10）"
        },
        {
          "n": 7,
          "action": "本图在里程碑门下仍能注册（在临时副本里跑）",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "本图在里程碑门下仍能注册（在临时副本里跑）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0002.md 退出 0：本图未被里程碑门误挡（AC-30）"
        },
        {
          "n": 8,
          "action": "AC-30/62 的字面 verify：milestones check 退 0",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m codist.milestones check",
            "expect_exit": 0
          },
          "do": "AC-30/62 的字面 verify：milestones check 退 0",
          "intent": "green",
          "expect": "`{python} -m codist.milestones check` 退出 0（AC-30/AC-62 的字面门）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08"
        ],
        "fail": [
          "C-02 退出 0 但把旧图判成失效",
          "C-03 退出 3（夹具缺输入，不是真的被拒）",
          "C-04 把 0003 之外的图也豁免",
          "C-01 通过但「新 revision 钉旧版」那条没有断言"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-20",
          "REQ-37",
          "REQ-46"
        ],
        "ac_refs": [
          "AC-30",
          "AC-54",
          "AC-62"
        ]
      },
      "touches": [
        "errors",
        "output"
      ],
      "declarations": {
        "authority_of": [
          "prd_revision#main",
          "prd_revision#stale_drawings",
          "prd_revision#check_milestone"
        ],
        "created": [
          {
            "path": "tests/fixtures/prd-revision/stale/",
            "reason": "rev 升版后 scope 求交为空的失效图夹具根"
          },
          {
            "path": "tests/fixtures/prd-revision/early/",
            "reason": "前置里程碑未收口的夹具根"
          },
          {
            "path": "tests/fixtures/prd-revision/unknown/",
            "reason": "milestone 不在已确认划分里的夹具根"
          },
          {
            "path": "tests/fixtures/prd-revision/close-bootstrap/",
            "reason": "收口器（DRW-0003）引导期例外的夹具根（DEC-10）"
          }
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "none",
          "input_hash": "两份 PRD 机器块与图纸 registry 的 sha256"
        },
        "error_taxonomy": [
          "input",
          "conflict",
          "not_found"
        ],
        "decision_refs": [
          "DEC-10",
          "DEC-11"
        ]
      }
    },
    {
      "task_id": "T06",
      "title": "doctor 环境判定与可移植性",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "command",
          "name": "codist.doctor",
          "shape": "[--json] [--credentials PATH]：逐项判依赖（解释器、包可导入、仓库布局、DSH 凭据），缺项退出 2 并报 E_DOCTOR_MISSING；成功打印固定键序的摘要；机密只报 set/unset",
          "req_refs": [
            "REQ-05"
          ],
          "infrastructure": {
            "owner": "doctor",
            "reason": "doctor 命令与判定项的实现归宿"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "凭据存在性只报 set/unset",
          "shape": "只看记录键在不在：在报 set、不在报 unset；不打印值、不联网、不建会话。shape_bad 与按记录键的三态判定随 REQ-59 归 DRW-0003（DEC-09）；dsh_bridge 只加 credential_state 一个只读符号",
          "req_refs": [
            "REQ-05"
          ],
          "infrastructure": {
            "owner": "dsh_bridge",
            "reason": "凭据存在性读取归 dsh_bridge"
          }
        },
        {
          "id": "D-03",
          "kind": "command",
          "name": "codist.portability check",
          "shape": "--all [--root PATH] [--paths-from FILE]：文件集取自被跟踪集合（git ls-files）或显式路径表；命中盘符/绝对路径/主机名/凭据报 E_PORT_* 并点名行号；未登记的命中一律 2；豁免只认 docs/PORTABILITY-EXEMPTIONS.json 里有 reason 与到期日的条目",
          "req_refs": [
            "REQ-05"
          ],
          "infrastructure": {
            "owner": "portability",
            "reason": "可移植性扫描与豁免的实现归宿"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "文档清理与豁免表",
          "shape": "清理 AGENTS.md（只改第 10 行，modified 声明）与 docs/** 的 8 份文档（writes 声明）里的盘符路径；代码与夹具里的盘符字面量（检测规则、fix 文案、反例）冻结并写入 docs/PORTABILITY-EXEMPTIONS.json（path、reason、due）；输出分开报「清理 n 处」与「冻结 m 处」",
          "req_refs": [
            "REQ-05"
          ],
          "infrastructure": {
            "owner": "portability",
            "reason": "豁免表与文档清理口径归 portability"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "五份夹具与两份收据测试",
          "shape": "tests/fixtures/portability/{leaky/,tracked-leaky.txt,tracked.txt}、tests/fixtures/dsh/credentials-no-record.yaml、docs/PORTABILITY-EXEMPTIONS.json；tests/test_doctor.py（AC-08，离线三态与缺项判定）、tests/test_portability.py（AC-09，含清理/冻结计数与排除集）",
          "req_refs": [
            "REQ-05"
          ],
          "infrastructure": {
            "owner": "T06",
            "reason": "夹具与收据测试集合；单文件归宿见 D-06/D-07"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/test_doctor.py",
          "shape": "离线三态、缺项判定与凭据只报 set/unset",
          "req_refs": [
            "REQ-05"
          ],
          "infrastructure": {
            "owner": "T06",
            "reason": "既有 M1 收据测试，被 T06 与 T10 引用"
          }
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/test_portability.py",
          "shape": "绝对路径/盘符/主机名/凭据扫描与豁免计数",
          "req_refs": [
            "REQ-05"
          ],
          "infrastructure": {
            "owner": "T06",
            "reason": "既有 M1 收据测试，被 T06 与 T10 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "离线三态夹具：set/unset 各一次、输出无凭据值、缺项路径报 E_DOCTOR_MISSING；不联网、不看真实宿主（真实自检归 REQ-59/M2）"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "绝对路径、盘符、主机名、明文凭据、未登记豁免五种输入各被点名；豁免条目缺 reason 或到期日即报"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-04",
          "assert": "清理后整仓扫 0（判据面 0 命中、冻结项单独计数且不是 0）；未跟踪的 .tmp-secret.txt 不在判据里"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-05",
          "assert": "leaky 夹具退出 2 并点名文件与行号，证明扫描不是空转"
        }
      ],
      "must_not": [
        "不得打印凭据值、不得联网、不得建会话、不得重启 DSH",
        "不得在 doctor 里写状态文件或缓存",
        "不得删 .tmp-secret.txt：删除与轮换都是 operator 动作（DEC-05）",
        "不得用豁免表把文档类的真问题吃掉：豁免只认代码/夹具里的必要字面量"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现 doctor 与 credential_state，跑 set/unset 收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_doctor",
            "expect_exit": 0
          },
          "do": "实现 doctor 与 credential_state，跑 set/unset 收据",
          "intent": "green",
          "expect": "tests.test_doctor 全绿：set/unset 与缺项路径，输出无凭据值（AC-08）"
        },
        {
          "n": 2,
          "action": "实现 portability 与豁免表，跑扫描收据",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_portability",
            "expect_exit": 0
          },
          "do": "实现 portability 与豁免表，跑扫描收据",
          "intent": "green",
          "expect": "tests.test_portability 全绿：绝对路径/盘符/主机名/凭据/未登记豁免各被点名（AC-09）"
        },
        {
          "n": 3,
          "action": "离线跑 doctor 的三态与缺项判定（不碰真实宿主）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_doctor",
            "expect_exit": 0
          },
          "do": "离线跑 doctor 的三态与缺项判定（不碰真实宿主）",
          "intent": "green",
          "expect": "tests.test_doctor 全绿：离线三态与缺项判定（AC-08）"
        },
        {
          "n": 4,
          "action": "清理文档类盘符后整仓扫一次",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.portability check --all",
            "expect_exit": 0
          },
          "do": "清理文档类盘符后整仓扫一次",
          "intent": "green",
          "expect": "`{python} -m codist.portability check --all` 退出 0：判据面 0 命中、冻结项单独计数（AC-09）"
        },
        {
          "n": 5,
          "action": "跑 leaky 夹具负例并断言退出 2 与 E_PORT_* 码",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if any(x.startswith('E_PORT_') for x in lines) else 1)\"",
            "expect_exit": 0
          },
          "do": "跑 leaky 夹具负例并断言退出 2 与 E_PORT_* 码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky` 退出 2 且输出含 `E_PORT_PATH`/`E_PORT_SECRET` 并点名文件行号（AC-09）"
        },
        {
          "n": 6,
          "action": "两份收据一起绿（收窄到本任务模块）",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_portability tests.test_doctor",
            "expect_exit": 0
          },
          "do": "两份收据一起绿（收窄到本任务模块）",
          "intent": "green",
          "expect": "tests.test_portability 与 tests.test_doctor 全绿（AC-08/AC-09）"
        },
        {
          "n": 7,
          "action": "执行 AC-08 的验收命令：真跑 EP-03 的 invoke（离线夹具判定，不联网、不建会话）",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.doctor --json",
            "expect_exit": 0
          },
          "do": "执行 AC-08 的验收命令：真跑 EP-03 的 invoke（离线夹具判定，不联网、不建会话）",
          "intent": "green",
          "expect": "`{python} -m codist.doctor --json` 退出 0：固定键序摘要，凭据只报 set/unset（AC-08）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07"
        ],
        "fail": [
          "C-03 退出 0 但输出里带了凭据值",
          "C-05 退 2 但没点名文件与行号",
          "C-04 靠豁免表把文档类的真问题吃掉",
          "C-06 出现改动前就通过、改动后失败的用例"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-05"
        ],
        "ac_refs": [
          "AC-08",
          "AC-09"
        ]
      },
      "touches": [
        "errors",
        "config"
      ],
      "declarations": {
        "authority_of": [
          "doctor#main",
          "portability#check",
          "dsh_bridge#credential_state"
        ],
        "modified": [
          {
            "path": "AGENTS.md",
            "lines": "10-10",
            "reason": "第 10 行引用另一个项目的绝对路径；改成仓库相对描述，其余行不动"
          }
        ],
        "writes": [
          "docs/DSH-BRIDGE.md",
          "docs/HANDOFF-REV18.md",
          "docs/HANDOFF-REV21.md",
          "docs/HANDOFF-SUPERVISOR.md",
          "docs/HANDOFF.md",
          "docs/HANDOFF_TWO_MACHINES.md",
          "docs/KICKOFF_PROMPT.txt",
          "docs/M1-CLOSE-BRIEF.md",
          "docs/PORTABILITY-EXEMPTIONS.json"
        ],
        "created": [
          {
            "path": "docs/PORTABILITY-EXEMPTIONS.json",
            "reason": "代码与夹具里盘符字面量的冻结清单（path、reason、due）"
          },
          {
            "path": "tests/fixtures/portability/tracked.txt",
            "reason": "离线可复跑的被跟踪文件集样例"
          },
          {
            "path": "tests/fixtures/portability/tracked-leaky.txt",
            "reason": "带盘符与凭据的路径表（反向调用用）"
          },
          {
            "path": "tests/fixtures/dsh/credentials-no-record.yaml",
            "reason": "有文件但没有记录键的凭据夹具（unset 反例）"
          },
          {
            "path": "tests/fixtures/portability/leaky/",
            "reason": "带盘符与明文凭据的夹具根（C-05 的 --root）"
          }
        ],
        "config": [
          {
            "name": "DSH_HOME",
            "source": "环境变量",
            "default": "无：缺失即 unset，不猜凭据位置",
            "runtime": "-m 启动时解析，只读不写"
          },
          {
            "name": "PYTHONPATH",
            "source": "环境变量",
            "default": "无：editable 安装后不需要",
            "runtime": "doctor 只报是否设置，不改它"
          }
        ],
        "error_taxonomy": [
          "input",
          "not_found",
          "system"
        ],
        "decision_refs": [
          "DEC-05",
          "DEC-09"
        ]
      }
    },
    {
      "task_id": "T07",
      "title": "关系层与干跑门禁",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/drawing_relations.py",
          "shape": "三条关系判定（按 AC-59，不实现 REQ-58）：步骤用到后置任务创建的入口报 E_STEP_USES_LATER_ENTRYPOINT；同一入口两个创建者报 E_ENTRY_CREATED_TWICE；模块无 wiring 触达报 E_MODULE_UNREACHABLE。口径：签名=模块+首个非选项 token；闭包=depends_on 与 task_accepted 传递；触达=wiring 端点 module#attr 左半（逐模块是 REQ-43 要求，现状按 path_prefix 归并=G-39，rev16 收紧）",
          "req_refs": [
            "REQ-43"
          ],
          "infrastructure": {
            "owner": "drawing_relations",
            "reason": "三条关系判定的实现归宿"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "干跑门禁",
          "shape": "新 revision 首次注册必须有 dispatch/<图纸>/dry-run.md 且缺口逐条处置（E_DRY_RUN_MISSING / E_DRY_RUN_OPEN）；已注册重复校验不重判时间戳（DEC-08）但仍判处置。缺口=含「缺口」/gap 段落的编号行（. 、 ) 都算，全篇唯一）；处置=表头含「处置」/disposition 的表行，空或含未处置/待定/TODO/open 即未处置，多表从严；稿次须为独立 rev<n> token 或 hash 前 8 位；首注册只判存在与对象，时序靠自述（G-40）",
          "req_refs": [
            "REQ-44"
          ],
          "infrastructure": {
            "owner": "drawing_relations",
            "reason": "干跑门禁归 drawing_relations"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "baseline 任务的额外约束",
          "shape": "kind 闭集在 T01 的 drawing_schema 里增 baseline；本任务判它的额外约束：must_not 必须含「不得改实现」（E_BASELINE_MUST_NOT），交付物不许是可执行命令类。该约束对 @1/@2 都判，没有旧图例外（REQ-45 没开口子）",
          "req_refs": [
            "REQ-43"
          ],
          "infrastructure": {
            "owner": "drawing_relations",
            "reason": "baseline 额外约束归 drawing_relations"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_drawing_relations.py 与六份夹具",
          "shape": "AC-59/AC-60 收据：步骤用后置入口被拒、每入口两创建者被拒、无 wiring 模块被拒、干跑缺失与缺口未处置各拒、baseline 缺 must_not 拒、已知但未收口的前置里程碑被拒；夹具 step-uses-later-entrypoint.md、entrypoint-created-twice.md、module-unreachable.md、baseline-without-mustnot.md、baseline-with-mustnot.md、milestone-not-ready.md",
          "req_refs": [
            "REQ-43",
            "REQ-44"
          ],
          "infrastructure": {
            "owner": "T07",
            "reason": "收据测试与六份夹具；单文件归宿见 D-05"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_drawing_relations.py",
          "shape": "三条关系判定、干跑门禁与 baseline 约束",
          "req_refs": [
            "REQ-43"
          ],
          "infrastructure": {
            "owner": "T07",
            "reason": "既有 M1 收据测试，被 T07/T10/T12 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "步骤用后置入口被拒并点名入口与任务；一个入口两个创建者被拒；无 wiring 的模块被拒；baseline 缺 must_not 被拒；baseline-with-mustnot.md 放行"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "本图在关系层与干跑门下仍能注册：EP-01 的调用链穿过 T02–T07 的符号不报错（判据是步骤入口）"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "step-uses-later-entrypoint.md 退 2 且首行 E_STEP_USES_LATER_ENTRYPOINT"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-04",
          "assert": "baseline-without-mustnot.md 退 2 且首行 E_BASELINE_MUST_NOT（负例；正例在 C-01 的单元测试里）"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-05",
          "assert": "milestone-not-ready.md 退 2 且首行 E_MILESTONE_NOT_READY（不是 UNKNOWN、不是 3）"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-06",
          "assert": "kind 闭集与合同面收据仍绿（baseline 在闭集内、yellow 被拒）"
        }
      ],
      "must_not": [
        "不得实现 REQ-58 的穿越/双属主规则：它属 M2，混进来会让本图 EP-01 自判红",
        "不得改 created_by 的语义：它仍表示创建者",
        "不得在每次重复校验时重判干跑时间戳",
        "不得把 dry-run.md 当成本任务的交付物"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现三条关系判定、干跑门禁与 baseline 约束，跑 AC-59/AC-60 的收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_drawing_relations",
            "expect_exit": 0
          },
          "do": "实现三条关系判定、干跑门禁与 baseline 约束，跑 AC-59/AC-60 的收据",
          "intent": "green",
          "expect": "tests.test_drawing_relations 全绿：后置入口/双创建者/无 wiring/baseline 缺 must_not/干跑缺口各拒（AC-59/AC-60）"
        },
        {
          "n": 2,
          "action": "本图在关系层与干跑门下仍能注册（在临时副本里跑）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "本图在关系层与干跑门下仍能注册（在临时副本里跑）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0002.md 退出 0：本图未被自己的规则判红（AC-59）"
        },
        {
          "n": 3,
          "action": "跑后置入口夹具负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/relations/step-uses-later-entrypoint.md 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_STEP_USES_LATER_ENTRYPOINT') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑后置入口夹具负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.drawing check --stage list tests/fixtures/relations/step-uses-later-entrypoint.md` 退出 2 且 stdout 首行是 `E_STEP_USES_LATER_ENTRYPOINT`（AC-59）"
        },
        {
          "n": 4,
          "action": "跑 baseline 缺 must_not 夹具负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.drawing check --stage list tests/fixtures/relations/baseline-without-mustnot.md 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_BASELINE_MUST_NOT') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑 baseline 缺 must_not 夹具负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.drawing check --stage list tests/fixtures/relations/baseline-without-mustnot.md` 退出 2 且 stdout 首行是 `E_BASELINE_MUST_NOT`（AC-61）"
        },
        {
          "n": 5,
          "action": "跑前置里程碑未就绪夹具负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_MILESTONE_NOT_READY') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑前置里程碑未就绪夹具负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` 退出 2 且 stdout 首行是 `E_MILESTONE_NOT_READY`（AC-59/AC-60）"
        },
        {
          "n": 6,
          "action": "kind 闭集的收据仍绿",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_drawing_contract",
            "expect_exit": 0
          },
          "do": "kind 闭集的收据仍绿",
          "intent": "green",
          "expect": "tests.test_drawing_contract 全绿：kind 闭集含 baseline、yellow 被拒（AC-61）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06"
        ],
        "fail": [
          "C-03/C-04 首行不是对应码",
          "C-05 退出 3（夹具缺输入）或首行是 E_MILESTONE_UNKNOWN",
          "C-02 退出 2：本图被自己实现的规则判红"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-43",
          "REQ-44"
        ],
        "ac_refs": [
          "AC-59",
          "AC-60"
        ]
      },
      "touches": [
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "drawing_relations#check_relations"
        ],
        "created": [
          {
            "path": "tests/fixtures/relations/step-uses-later-entrypoint.md",
            "reason": "步骤用到后置入口的反例图纸"
          },
          {
            "path": "tests/fixtures/relations/entrypoint-created-twice.md",
            "reason": "一个入口两个创建者的反例图纸"
          },
          {
            "path": "tests/fixtures/relations/module-unreachable.md",
            "reason": "模块无 wiring 的反例图纸"
          },
          {
            "path": "tests/fixtures/relations/baseline-without-mustnot.md",
            "reason": "baseline 任务缺 must_not 的反例图纸"
          },
          {
            "path": "tests/fixtures/relations/baseline-with-mustnot.md",
            "reason": "baseline 任务的正例图纸（kind 与 must_not 两半）"
          },
          {
            "path": "tests/fixtures/relations/milestone-not-ready.md",
            "reason": "已知但未收口的前置里程碑坏图（W-06/C-05 的输入）"
          }
        ],
        "error_taxonomy": [
          "input",
          "conflict"
        ],
        "decision_refs": [
          "DEC-08"
        ]
      }
    },
    {
      "task_id": "T08",
      "title": "PRD 侧契约：术语、闭集名字、锚点基线",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "术语表判定",
          "shape": "需求文本出现 glossary 外的术语报 E_TERM_UNDEFINED 并点名术语；术语定义本身没有 source_refs 报 E_TERM_NO_SOURCE；宁可拒也不默默放过",
          "req_refs": [
            "REQ-41"
          ],
          "infrastructure": {
            "owner": "prd_checks",
            "reason": "术语表判定归 prd_checks"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "闭集名字与规模",
          "shape": "PRD 里以闭集形式出现的名字（事件类型、prerequisite 谓词、错误码）必须在代码闭集里，规模与常量不符报 warning E_REQ_REF_UNKNOWN；只报不拒，但必须处置",
          "req_refs": [
            "REQ-52"
          ],
          "infrastructure": {
            "owner": "prd_checks",
            "reason": "闭集名字与规模判定归 prd_checks"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "AC 命令可达",
          "shape": "每条 AC 的 verify 命令都必须解析到真实模块或测试文件（`sources check --prd` 的 AC 可达判定）；解析不到报 warning E_AC_UNREACHABLE 并点名 AC；本图新增 6 条 AC 的测试落地后，M1 范围不可达只剩 rev24 的 AC-29 与 AC-05 的命令面（DEC-11/18）",
          "req_refs": [
            "REQ-53"
          ],
          "infrastructure": {
            "owner": "sources",
            "reason": "AC 命令可达判定归 sources"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "锚点基线",
          "shape": "基线文件 docs/anchors.baseline.json：sources check --prd 默认加载它，缺文件硬拒；**重建前先按旧基线做单调性校验**（当前记录缺了基线中的锚点、或 prd/to_prd 降级 → 拒），通过才写；拒时旧字节保留、重复执行幂等；旧基线不存在时按首次创建处理。只能由 sources baseline --write 重写（同内容不产生新字节）",
          "req_refs": [
            "REQ-28",
            "REQ-60"
          ],
          "infrastructure": {
            "owner": "sources",
            "reason": "锚点基线的默认加载与重写归 sources"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "三份收据测试与两份夹具",
          "shape": "tests/test_prd_checks.py、tests/test_sources.py、tests/test_anchor_baseline.py；AC-57/68/69/76/38/39 收据：术语缺席被拒、闭集名字只 warning、AC 不可达只 warning、基线含 A 而当前缺 A → 拒、retired[] 放行；夹具 sources/baseline-missing.json、prd/glossary-missing.md、anchors/{baseline.json,current-missing-anchor.json,current-ok.json}",
          "req_refs": [
            "REQ-28",
            "REQ-41",
            "REQ-52",
            "REQ-53",
            "REQ-60"
          ],
          "infrastructure": {
            "owner": "T08",
            "reason": "收据测试与两份夹具；单文件归宿见 D-06/D-07"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/test_prd_checks.py",
          "shape": "术语、闭集名字与 AC 命令可达",
          "req_refs": [
            "REQ-41"
          ],
          "infrastructure": {
            "owner": "T08",
            "reason": "既有 M1 收据测试，被 T08 C-04 与 T10 C-15 引用"
          }
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/test_sources.py",
          "shape": "锚点核对与锚点基线",
          "req_refs": [
            "REQ-28"
          ],
          "infrastructure": {
            "owner": "T08",
            "reason": "既有 M1 收据测试，被 T08 C-05 与 T10 C-15 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "基线判定方向：基线含 A、当前缺 A → 拒；基线缺席硬拒；retired[] 四段齐全时放行"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-01",
          "assert": "重建语义：拒时旧字节保留、重复执行幂等（都在隔离测试里）；C-02 只证明真实文件成功落盘"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "真实仓库上双向核对退出 0：锚点→REQ 与 REQ→锚点两侧都不单向"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-04",
          "assert": "术语缺席被拒并点名术语；闭集名字与 AC 不可达只出 warning，退出码仍是 0"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-06",
          "assert": "PRD 校验退出 0 且 warning 条数不增加（warning 不升级成拒绝）"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-02",
          "assert": "真实 docs/anchors.baseline.json 成功落盘，且可由 sources check --prd 读回"
        }
      ],
      "must_not": [
        "不得改 prd/PRD-0001.md：PRD 永远 operator 确认",
        "不得删任何锚点、不得把 prd/to_prd 降级为 undecided",
        "不得把 warning 升级成拒绝（REQ-52/53 只报不拒）",
        "不得让基线缺席时静默跳过"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现基线判定与默认加载，并在隔离测试里锁三条：基线含 A、当前缺 A → 拒；拒时旧字节保留；重复执行幂等",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_anchor_baseline",
            "expect_exit": 0
          },
          "do": "实现基线判定与默认加载，并在隔离测试里锁三条：基线含 A、当前缺 A → 拒；拒时旧字节保留；重复执行幂等",
          "intent": "green",
          "expect": "tests.test_anchor_baseline 全绿：三条单调性断言各命中（AC-76）"
        },
        {
          "n": 2,
          "action": "重建锚点基线：真实文件成功落盘（在临时副本执行，不写真仓库 docs/）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.sources baseline --write",
            "expect_exit": 0
          },
          "do": "重建锚点基线：真实文件成功落盘（在临时副本执行，不写真仓库 docs/）",
          "intent": "green",
          "expect": "`{python} -m codist.sources baseline --write` 退出 0 且 docs/anchors.baseline.json 落盘（AC-76）"
        },
        {
          "n": 3,
          "action": "双向核对在真实需求记录上仍绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.sources check --prd prd/PRD-0001.md",
            "expect_exit": 0
          },
          "do": "双向核对在真实需求记录上仍绿",
          "intent": "green",
          "expect": "`{python} -m codist.sources check --prd prd/PRD-0001.md` 退出 0：锚点与 REQ 双向核对（AC-39）"
        },
        {
          "n": 4,
          "action": "术语与闭集名字的收据",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_prd_checks",
            "expect_exit": 0
          },
          "do": "术语与闭集名字的收据",
          "intent": "green",
          "expect": "tests.test_prd_checks 全绿：术语缺席拒、闭集名字与 AC 不可达只 warning（AC-57/AC-68/AC-69）"
        },
        {
          "n": 5,
          "action": "锚点侧的既有收据仍绿",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.test_sources",
            "expect_exit": 0
          },
          "do": "锚点侧的既有收据仍绿",
          "intent": "green",
          "expect": "tests.test_sources 全绿：锚点侧既有收据（AC-38/AC-39）"
        },
        {
          "n": 6,
          "action": "PRD 校验退出 0：warning 只报不拒",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
            "expect_exit": 0
          },
          "do": "PRD 校验退出 0：warning 只报不拒",
          "intent": "green",
          "expect": "`{python} -m codist.prd check prd/PRD-0001.md` 退出 0：warning 不升级为拒绝（AC-68/AC-69）"
        },
        {
          "n": 7,
          "action": "执行 AC-38 的验收命令：真跑 EP-05 的最短形态（默认锚点基线）",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.sources check",
            "expect_exit": 0
          },
          "do": "执行 AC-38 的验收命令：真跑 EP-05 的最短形态（默认锚点基线）",
          "intent": "green",
          "expect": "`{python} -m codist.sources check` 退出 0（AC-38）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07"
        ],
        "fail": [
          "C-06 退出 2（把 warning 变成拒绝）",
          "C-02 退出 0 但基线文件没落盘（写进临时目录不算）",
          "C-03 通过但基线文件不在仓库里（等于没判）"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-28",
          "REQ-41",
          "REQ-52",
          "REQ-53",
          "REQ-60"
        ],
        "ac_refs": [
          "AC-38",
          "AC-39",
          "AC-57",
          "AC-68",
          "AC-69",
          "AC-76"
        ]
      },
      "touches": [
        "errors",
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "prd#main",
          "prd_checks#check_glossary",
          "sources#check_baseline"
        ],
        "created": [
          {
            "path": "docs/anchors.baseline.json",
            "reason": "锚点基线（REQ-60 要求提交进仓库；默认加载，缺失硬拒）"
          },
          {
            "path": "tests/fixtures/sources/baseline-missing.json",
            "reason": "基线里少一条锚点的反例"
          },
          {
            "path": "tests/fixtures/prd/glossary-missing.md",
            "reason": "用了未定义术语的最小 PRD"
          },
          {
            "path": "tests/test_anchor_baseline.py",
            "reason": "AC-76 的收据（可独立创建）"
          },
          {
            "path": "tests/fixtures/anchors/baseline.json",
            "reason": "基线含 A 的正向夹具（AC-76 负例对照）"
          },
          {
            "path": "tests/fixtures/anchors/current-missing-anchor.json",
            "reason": "当前记录缺基线锚点 A 的负例夹具"
          },
          {
            "path": "tests/fixtures/anchors/current-ok.json",
            "reason": "当前记录完整、用于幂等与放行的夹具"
          }
        ],
        "error_taxonomy": [
          "input",
          "not_found",
          "system"
        ],
        "contracts": [
          {
            "name": "codist/anchors-baseline",
            "version": "1",
            "breaking": false
          }
        ],
        "decision_refs": [
          "DEC-02",
          "DEC-11",
          "DEC-19"
        ]
      }
    },
    {
      "task_id": "T09",
      "title": "账本封套与缓存等价",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "ledger_core#envelope_report",
          "shape": "11 字段逐条在场、type 在 31 类闭集、hash 可从 prev_hash 复算、payload ≤4 KiB；纯函数，只读事件列表，不碰文件系统，不看 HEAD 缓存",
          "req_refs": [
            "REQ-02"
          ],
          "infrastructure": {
            "owner": "ledger_core",
            "reason": "envelope_report 是 ledger_core 的只读符号"
          }
        },
        {
          "id": "D-02",
          "kind": "command",
          "name": "codist.ledger verify --schema / --payload-limit",
          "shape": "两个只读子模式：成功打印字段数、闭集规模与事件数；失败退出 2 且首行 {code}: {detail}（E_LEDGER_SCHEMA / E_PAYLOAD_TOO_LARGE）；不写事件、不重建",
          "req_refs": [
            "REQ-02"
          ],
          "infrastructure": {
            "owner": "ledger",
            "reason": "verify 的两个只读子模式归 ledger"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "缓存等价收据",
          "shape": "显式删掉再重建、以及把 ledger/HEAD.json 改成与链不一致，两种输入下读面结果与全量回放逐字相同、事件数不变、不追加 system.recovered；AC-02 的机器半改指这个真实缓存（DEC-17）；督导 tick 的人工半边见 DEC-12",
          "req_refs": [
            "REQ-01"
          ],
          "infrastructure": {
            "owner": "ledger_core",
            "reason": "缓存等价判定归 ledger_core 的只读报告"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_ledger_schema.py、tests/test_ledger_head.py 与两份夹具",
          "shape": "AC-03/AC-04/AC-02 收据：字段缺失、未知 type、hash 不复算、超限 payload 四种输入各拒；HEAD 两态等价；夹具 ledger-payload/oversize/、ledger-payload/bad-envelope/",
          "req_refs": [
            "REQ-01",
            "REQ-02"
          ],
          "infrastructure": {
            "owner": "T09",
            "reason": "收据测试与两份夹具；单文件归宿见 D-05/D-06"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_ledger_schema.py",
          "shape": "封套字段、type 闭集、hash 复算与 payload 上限",
          "req_refs": [
            "REQ-02"
          ],
          "infrastructure": {
            "owner": "T09",
            "reason": "既有 M1 收据测试，被 T09 C-01 与 T10 C-15 引用"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/test_ledger_head.py",
          "shape": "删/改坏 HEAD 后的缓存等价",
          "req_refs": [
            "REQ-01"
          ],
          "infrastructure": {
            "owner": "T09",
            "reason": "既有 M1 收据测试，被 T09 C-04 与 T10 C-15 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "四种坏输入各自报自己的码；31 类闭集规模与 EVENT_TYPES 一致；hash 复算与链校验同源"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "真实账本上 --schema 退出 0，打印 11 字段与 31 类；事件数与 verify --full 一致"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-04",
          "assert": "删掉 HEAD 与改坏 HEAD 两种输入下读取结果逐字相同，且账本不追加 system.recovered（显式造过再删，不靠本来就在）"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-05",
          "assert": "verify --full 仍退出 0：新增两个子模式没有动校验路径，也没有写事件"
        }
      ],
      "must_not": [
        "不得改事件封套语义或 31 类闭集",
        "不得在校验路径重建 HEAD 或写事件",
        "不得用 HEAD 缓存代替全量段",
        "不得靠「快照本来就不存在」蒙过 AC-02 的收据"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现封套报告与两个只读子模式，跑 AC-03/AC-04 的收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_ledger_schema",
            "expect_exit": 0
          },
          "do": "实现封套报告与两个只读子模式，跑 AC-03/AC-04 的收据",
          "intent": "green",
          "expect": "tests.test_ledger_schema 全绿：四种坏输入各报码、31 类闭集与 EVENT_TYPES 一致（AC-03/AC-04）"
        },
        {
          "n": 2,
          "action": "在真实账本上跑一次封套子模式",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.ledger verify --schema",
            "expect_exit": 0
          },
          "do": "在真实账本上跑一次封套子模式",
          "intent": "green",
          "expect": "`{python} -m codist.ledger verify --schema` 退出 0：11 字段与 31 类，事件数与 --full 一致（AC-03）"
        },
        {
          "n": 3,
          "action": "payload 上限子模式跑一次",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.ledger verify --payload-limit",
            "expect_exit": 0
          },
          "do": "payload 上限子模式跑一次",
          "intent": "green",
          "expect": "`{python} -m codist.ledger verify --payload-limit` 退出 0（AC-04）"
        },
        {
          "n": 4,
          "action": "缓存两态等价的收据",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_ledger_head",
            "expect_exit": 0
          },
          "do": "缓存两态等价的收据",
          "intent": "green",
          "expect": "tests.test_ledger_head 全绿：删/改坏 HEAD 后读面与全量回放逐字相同、不追加 system.recovered（AC-02）"
        },
        {
          "n": 5,
          "action": "全量校验不受影响",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.ledger verify --full",
            "expect_exit": 0
          },
          "do": "全量校验不受影响",
          "intent": "green",
          "expect": "`{python} -m codist.ledger verify --full` 退出 0：校验路径不写事件（AC-03/AC-04）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05"
        ],
        "fail": [
          "C-02 退出 0 但读的是 HEAD 缓存而不是全部段",
          "C-05 变成写事件（校验路径不许写）",
          "C-04 通过但测试没有真的造过一份快照",
          "C-01 通过但 31 类闭集是从 PRD 抄的字面量，不是 EVENT_TYPES"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-01",
          "REQ-02"
        ],
        "ac_refs": [
          "AC-02",
          "AC-03",
          "AC-04"
        ]
      },
      "touches": [
        "errors",
        "persistence"
      ],
      "declarations": {
        "authority_of": [
          "ledger#main",
          "ledger_core#envelope_report"
        ],
        "created": [
          {
            "path": "tests/fixtures/ledger-payload/oversize/",
            "reason": "payload 超过 4 KiB 的账本夹具根"
          },
          {
            "path": "tests/fixtures/ledger-payload/bad-envelope/",
            "reason": "封套字段缺失的账本夹具根"
          }
        ],
        "idempotency": {
          "key": [
            "seq"
          ],
          "unique": [
            "seq"
          ],
          "transaction": "只读校验，不写账本"
        },
        "error_taxonomy": [
          "input",
          "not_found"
        ],
        "decision_refs": [
          "DEC-12"
        ]
      }
    },
    {
      "task_id": "T10",
      "title": "收口：八入口 e2e、三组单元收据与干净环境",
      "kind": "integration",
      "depends_on": [
        "T01",
        "T02",
        "T03",
        "T04",
        "T05",
        "T06",
        "T07",
        "T08",
        "T09",
        "T11",
        "T12"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)",
        "task_accepted(T03)",
        "task_accepted(T04)",
        "task_accepted(T05)",
        "task_accepted(T06)",
        "task_accepted(T07)",
        "task_accepted(T08)",
        "task_accepted(T09)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "tests/test_contract_e2e.py",
          "shape": "在临时副本里按序跑八个入口的 e2e，断言退出码、首行码与账本事件数；不碰仓库真账本；同一副本重跑两次结果逐字相同",
          "req_refs": [
            "REQ-02",
            "REQ-05",
            "REQ-37",
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T10",
            "reason": "八入口 e2e 收据由本任务交付"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "dispatch/DRW-0002/receipt.md（created）",
          "shape": "C → 命令 → 退出码 一张表，八个入口、三组单元收据、require-checks 与干净环境复跑逐条对照；判据 1 是每条 C 有且只有一条可复跑收据，不数测试条数",
          "req_refs": [
            "REQ-02",
            "REQ-37"
          ],
          "infrastructure": {
            "owner": "T10",
            "reason": "收口收据文档由本任务交付"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_install_clean_env.py",
          "shape": "AC-65 的真实复跑两段：①真仓库跑字面 {python} -m codist.plan --check 退 0；②临时副本里建 venv（--system-site-packages，离线可用）、pip install -e . --no-build-isolation、清空 PYTHONPATH、先 plan --write 再 plan --check，两步都退 0；失败时打印 venv 路径与 stderr 原样",
          "req_refs": [
            "REQ-05",
            "REQ-49"
          ],
          "infrastructure": {
            "owner": "T10",
            "reason": "AC-65 的干净环境收据由本任务交付"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-12",
          "assert": "八个入口的 e2e 在临时副本上各退出 0；EP-03 走离线测试也退 0；有失效图或未就绪里程碑时对应入口退出 2"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-12",
          "assert": "八个入口的 e2e 在临时副本上各退出 0；有失效图或未就绪里程碑时对应入口退出 2，不是全绿"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-11",
          "assert": "默认注册已要求六项检查；--require-checks 的重申同样通过，少一项即退 2 报 E_CHECK_MISSING"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-13",
          "assert": "声明闭集（含 @2）、属主、决策记录、八问四组单元收据全绿；另两组在 C-14 与 C-15"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-16",
          "assert": "C-16 的外层断言退出 0：内层 unittest -v 两个目标用例都 ok、输出无 skipped；真仓库 plan --check 退 0，副本里 write→check 都退 0"
        }
      ],
      "must_not": [
        "不得为了通过自检放宽任何校验或豁免范围",
        "不得把干净环境复跑再推给「验收轮」：它就是 C-16",
        "不得在收口里改别人的文件"
      ],
      "steps": [
        {
          "n": 1,
          "action": "收口前在临时根重生成进度表并验过期判定（不写真仓库）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_plan",
            "expect_exit": 0
          },
          "do": "收口前在临时根重生成进度表并验过期判定（不写真仓库）",
          "intent": "green",
          "expect": "tests.test_plan 全绿，退出 0：临时根的生成与过期判定都成立（REQ-49/AC-65 的前置）"
        },
        {
          "n": 2,
          "action": "进度表与账本一致（在 T10 被接受之前必须绿）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.plan --check",
            "expect_exit": 0
          },
          "do": "进度表与账本一致（在 T10 被接受之前必须绿）",
          "intent": "green",
          "expect": "`{python} -m codist.plan --check` 退出 0（AC-65）"
        },
        {
          "n": 3,
          "action": "入口 EP-01：对本次签署稿（rev26）的重复校验（在临时副本里跑）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "入口 EP-01：对本次签署稿（rev26）的重复校验（在临时副本里跑）",
          "intent": "green",
          "expect": "drawing check drawings/DRW-0002.md 退出 0（EP-01）"
        },
        {
          "n": 4,
          "action": "入口 EP-02：失效扫描",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.prd_revision scan",
            "expect_exit": 0
          },
          "do": "入口 EP-02：失效扫描",
          "intent": "green",
          "expect": "`{python} -m codist.prd_revision scan` 退出 0（EP-02）"
        },
        {
          "n": 5,
          "action": "入口 EP-03：离线跑 doctor 判定（与 EP-03 的 e2e 同一条命令）",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.test_doctor",
            "expect_exit": 0
          },
          "do": "入口 EP-03：离线跑 doctor 判定（与 EP-03 的 e2e 同一条命令）",
          "intent": "green",
          "expect": "tests.test_doctor 全绿（EP-03 离线判定）"
        },
        {
          "n": 6,
          "action": "入口 EP-04：可移植性（清理后 0，冻结项单列）",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.portability check --all",
            "expect_exit": 0
          },
          "do": "入口 EP-04：可移植性（清理后 0，冻结项单列）",
          "intent": "green",
          "expect": "`{python} -m codist.portability check --all` 退出 0（EP-04）"
        },
        {
          "n": 7,
          "action": "入口 EP-05：需求记录双向核对",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.sources check --prd prd/PRD-0001.md",
            "expect_exit": 0
          },
          "do": "入口 EP-05：需求记录双向核对",
          "intent": "green",
          "expect": "`{python} -m codist.sources check --prd prd/PRD-0001.md` 退出 0（EP-05）"
        },
        {
          "n": 8,
          "action": "入口 EP-06：账本封套",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m codist.ledger verify --schema",
            "expect_exit": 0
          },
          "do": "入口 EP-06：账本封套",
          "intent": "green",
          "expect": "`{python} -m codist.ledger verify --schema` 退出 0（EP-06）"
        },
        {
          "n": 9,
          "action": "入口 EP-07：越界判定跑一次，只改 import 行的 diff 必须放行",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
            "expect_exit": 0
          },
          "do": "入口 EP-07：越界判定跑一次，只改 import 行的 diff 必须放行",
          "intent": "green",
          "expect": "`{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` 退出 0（EP-07）"
        },
        {
          "n": 10,
          "action": "入口 EP-08：PRD 校验单跑一次（warning 不拒）",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
            "expect_exit": 0
          },
          "do": "入口 EP-08：PRD 校验单跑一次（warning 不拒）",
          "intent": "green",
          "expect": "`{python} -m codist.prd check prd/PRD-0001.md` 退出 0（EP-08）"
        },
        {
          "n": 11,
          "action": "--require-checks 不看注册表：任何 full 带旗标都要求六项齐全（正例：六项全在；在临时副本里跑）",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m codist.drawing check --require-checks drawings/DRW-0002.md",
            "expect_exit": 0
          },
          "do": "--require-checks 不看注册表：任何 full 带旗标都要求六项齐全（正例：六项全在；在临时副本里跑）",
          "intent": "green",
          "expect": "`{python} -m codist.drawing check --require-checks drawings/DRW-0002.md` 退出 0（六项检查全在）"
        },
        {
          "n": 12,
          "action": "把八个入口串成一条 e2e，并跑 EP-07 的负例",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m unittest tests.test_contract_e2e",
            "expect_exit": 0
          },
          "do": "把八个入口串成一条 e2e，并跑 EP-07 的负例",
          "intent": "green",
          "expect": "tests.test_contract_e2e 全绿：八入口各退出 0，坏输入退 2 且首行码成立，账本不追加（AC-03/AC-54/AC-77…80）"
        },
        {
          "n": 13,
          "action": "三组单元收据之一：闭集与 @2、属主、记录、八问",
          "run": {
            "id": "C-13",
            "cmd": "{python} -m unittest tests.test_declaration_model tests.test_declaration_at2 tests.test_ownership tests.test_decision_record tests.test_contract_checklist",
            "expect_exit": 0
          },
          "do": "三组单元收据之一：闭集与 @2、属主、记录、八问",
          "intent": "green",
          "expect": "tests.test_declaration_model、tests.test_declaration_at2、tests.test_ownership、tests.test_decision_record、tests.test_contract_checklist 全绿（AC-77…80）"
        },
        {
          "n": 14,
          "action": "三组单元收据之二：版本、关系、环境",
          "run": {
            "id": "C-14",
            "cmd": "{python} -m unittest tests.test_prd_revision tests.test_drawing_relations tests.test_doctor tests.test_portability",
            "expect_exit": 0
          },
          "do": "三组单元收据之二：版本、关系、环境",
          "intent": "green",
          "expect": "tests.test_prd_revision、tests.test_drawing_relations、tests.test_doctor、tests.test_portability 全绿（AC-54/AC-59/AC-60/AC-08/AC-09）"
        },
        {
          "n": 15,
          "action": "三组单元收据之三：账本封套、缓存、PRD 侧、锚点",
          "run": {
            "id": "C-15",
            "cmd": "{python} -m unittest tests.test_ledger_schema tests.test_ledger_head tests.test_prd_checks tests.test_sources tests.test_anchor_baseline",
            "expect_exit": 0
          },
          "do": "三组单元收据之三：账本封套、缓存、PRD 侧、锚点",
          "intent": "green",
          "expect": "tests.test_ledger_schema、tests.test_ledger_head、tests.test_prd_checks、tests.test_sources、tests.test_anchor_baseline 全绿（AC-02/AC-03/AC-04/AC-38/AC-39/AC-57/AC-68/AC-69/AC-76）"
        },
        {
          "n": 16,
          "action": "干净环境复跑（AC-65）：真仓库 check + 仓库外临时副本 venv；跳过即失败",
          "run": {
            "id": "C-16",
            "cmd": "{python} -m unittest -v tests.test_install_clean_env 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); sys.exit(0 if 'FAILED' not in out and 'ERROR' not in out and 'skipped' not in out and 'test_editable_install_then_plan_write_and_check' in out and 'test_plan_check_is_green' in out and ' ... ok' in out else 1)\"",
            "expect_exit": 0
          },
          "do": "干净环境复跑（AC-65）：真仓库 check + 仓库外临时副本 venv；跳过即失败",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m unittest -v tests.test_install_clean_env` 退出 0，两个目标用例都打印 ok，输出无 skipped（AC-65）"
        },
        {
          "n": 17,
          "action": "全量回归",
          "run": {
            "id": "C-17",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          },
          "do": "全量回归",
          "intent": "green",
          "expect": "`{python} -m unittest discover -s tests -t .` 退出 0，0 failures / 0 errors"
        },
        {
          "n": 18,
          "action": "补跑入口 EP-03 的 e2e（AC-08 的同一命令）：doctor --json 证明环境判定这一条入口本身",
          "run": {
            "id": "C-18",
            "cmd": "{python} -m codist.doctor --json",
            "expect_exit": 0
          },
          "do": "补跑入口 EP-03 的 e2e（AC-08 的同一命令）：doctor --json 证明环境判定这一条入口本身",
          "intent": "green",
          "expect": "`{python} -m codist.doctor --json` 退出 0（EP-03 的 e2e，AC-08）"
        },
        {
          "n": 19,
          "action": "消费 DRW-0004 的 milestones check（本图不声明该入口）：证明里程碑门这一条外部入口本身",
          "run": {
            "id": "C-19",
            "cmd": "{python} -m codist.milestones check",
            "expect_exit": 0
          },
          "do": "消费 DRW-0004 的 milestones check（本图不声明该入口）：证明里程碑门这一条外部入口本身",
          "intent": "green",
          "expect": "`{python} -m codist.milestones check` 退出 0（AC-30/AC-62 的同一命令）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08",
          "C-09",
          "C-10",
          "C-11",
          "C-12",
          "C-13",
          "C-14",
          "C-15",
          "C-16",
          "C-17",
          "C-18",
          "C-19"
        ],
        "fail": [
          "C-02 在 T10 接受前没绿（先 check 后 write 的顺序已删）",
          "只跑了八个入口、没跑三组单元收据",
          "C-11 通过但检查器只挂上四个",
          "C-16 只在仓库内跑、没在仓库外目录验证导入来自安装副本"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-02",
          "REQ-05",
          "REQ-37",
          "REQ-49",
          "REQ-61"
        ],
        "ac_refs": [
          "AC-03",
          "AC-54",
          "AC-65",
          "AC-77",
          "AC-78",
          "AC-79",
          "AC-80"
        ]
      },
      "touches": [
        "errors"
      ],
      "declarations": {
        "authority_of": [],
        "error_taxonomy": [
          "input",
          "conflict"
        ],
        "decision_refs": [
          "DEC-06",
          "DEC-12",
          "DEC-14",
          "DEC-15"
        ],
        "created": [
          {
            "path": "dispatch/DRW-0002/receipt.md",
            "reason": "收口的 C → 命令 → 退出码 表（新文档）"
          },
          {
            "path": "tests/test_contract_e2e.py",
            "reason": "八入口串跑的 e2e 收据"
          },
          {
            "path": "tests/test_install_clean_env.py",
            "reason": "AC-65 的干净环境收据"
          }
        ],
        "generated": [
          "docs/PROGRESS.md"
        ]
      }
    },
    {
      "task_id": "T11",
      "title": "把写权移交改成注册产物里的数据",
      "kind": "fix",
      "depends_on": [
        "T01",
        "T02"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/ownership.py",
          "shape": "新增 handover_entries / handover_map / handover_issues：移交条目从已注册机器块的 handover[] 派生，承接图已注册才生效、同模块后写覆盖先写；属主派生规则①与注册期的跨图重复声明都改读这份数据；源码里的 HANDOVER 常量删除，只保留只读的自持视图（承接图=声明图）供旧收据核对",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "ownership",
            "reason": "handover 数据派生归 ownership"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/drawing_schema.py",
          "shape": "机器块顶层允许 handover（数组）；形状与目标语义由 ownership.handover_issues 判，不在 schema 里重复一份规则",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "drawing_schema",
            "reason": "机器块顶层 handover 的形状归 drawing_schema"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_owner_handover_data.py",
          "shape": "五条收据：承接图未注册时条目只是记录（属主不变）；承接图进已注册集合后规则①改指它；同模块后写覆盖先写；形状错误分别报 E_FIELD_MISSING / E_ID_FORMAT / E_OWNER_UNKNOWN / E_OWNER_DUPLICATE；模块里没有可改的移交常量",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T11",
            "reason": "handover 数据收据测试由本任务交付"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_drawing_schema.py",
          "shape": "结构、标识、确认与 kind 闭集",
          "req_refs": [
            "REQ-61"
          ],
          "infrastructure": {
            "owner": "T11",
            "reason": "既有 M1 收据测试，被 T11 C-02 引用"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 全绿；handover 数据生效/未生效/后写覆盖三组断言各命中一次"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "C-02 全绿：既有 850 条用例里，只有本图 rev17 新增的 handover 条目改变属主派生，其它派生不变"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "本图 rev17 的 full check 通过（含 --require-checks）；handover 13 条全部解析成合法目标"
        }
      ],
      "must_not": [
        "不得保留任何源码里的移交常量或硬编码表",
        "不得让承接图未注册的条目提前生效",
        "不得在 handover 之外再开第二条移交通道（OWNERS 表仍只写本图任务）"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写移交数据的派生与校验，并删掉源码常量",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_owner_handover_data",
            "expect_exit": 0
          },
          "do": "写移交数据的派生与校验，并删掉源码常量",
          "intent": "green",
          "expect": "tests.test_owner_handover_data 全绿：承接图未注册不生效、注册后改指、后写覆盖、形状错误各报码（AC-78）"
        },
        {
          "n": 2,
          "action": "属主与注册侧的回归",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_ownership tests.test_owner_handover tests.test_scope_drift_owners tests.test_drawing_schema",
            "expect_exit": 0
          },
          "do": "属主与注册侧的回归",
          "intent": "green",
          "expect": "tests.test_ownership、tests.test_owner_handover、tests.test_scope_drift_owners、tests.test_drawing_schema 全绿（AC-78）"
        },
        {
          "n": 3,
          "action": "本图 rev26 复验（重复校验，不追加事件；在临时副本里跑）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md --require-checks",
            "expect_exit": 0
          },
          "do": "本图 rev26 复验（重复校验，不追加事件；在临时副本里跑）",
          "intent": "green",
          "expect": "`{python} -m codist.drawing check drawings/DRW-0002.md --require-checks` 退出 0（handover 条目全部解析）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03"
        ],
        "fail": [
          "C-01 通过但承接图未注册时规则①就已经改指他图",
          "C-02 通过但 HANDOVER 常量仍在模块里",
          "C-03 只在 --root 指向别处时通过"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-61"
        ],
        "ac_refs": [
          "AC-78"
        ]
      },
      "touches": [
        "persistence"
      ],
      "declarations": {
        "authority_of": [
          "ownership#owner_of",
          "drawing_schema#check_structure"
        ],
        "created": [
          {
            "path": "tests/test_owner_handover_data.py",
            "reason": "REQ-61/AC-78 的数据来源：读机器块的 handover[] 判生效条件，不对应任何代码模块"
          }
        ],
        "idempotency": {
          "key": [
            "drawing_id",
            "revision",
            "module"
          ],
          "unique": [
            "module"
          ],
          "transaction": "只读派生：同一份注册产物重复算出的属主相同；不写任何文件"
        }
      }
    },
    {
      "task_id": "T12",
      "title": "M1 证据夹具：milestone-not-ready 改指 M6（读当前根）",
      "kind": "baseline",
      "depends_on": [
        "T07"
      ],
      "prerequisite": [
        "task_accepted(T07)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "tests/fixtures/relations/milestone-not-ready.md",
          "shape": "把夹具的 milestone 从 M2 改指 M6：M6 已收口后走冻结分支，E_MILESTONE_NOT_READY 仍成立；夹具读当前根的 PRD/账本输入（不再自带副本），路径与命令不变，M1 的 C-05 因此不用改（不碰已受理任务的断言）",
          "req_refs": [
            "REQ-43"
          ],
          "infrastructure": {
            "owner": "T12",
            "reason": "M6 里程碑负例夹具由本任务改造"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "dispatch/DRW-0002/T12/receipt.md",
          "shape": "收据：改后的夹具在本仓 M1/M6 收口前后都给同一码 E_MILESTONE_NOT_READY；并记明“完全自足 root”顺延为 G-10（自带 PRD 会随 PRD 升版漂，等于制造第二个会漂的真相）",
          "req_refs": [
            "REQ-44"
          ],
          "infrastructure": {
            "owner": "T12",
            "reason": "T12 的施工收据文档"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "夹具的 check 退出 2、stdout 首行 E_MILESTONE_NOT_READY；M6 已收口走冻结分支，M1 收口不影响这条"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "关系层与 M1 证据表全绿：夹具路径没变，C-05 不需要改"
        }
      ],
      "must_not": [
        "不得改实现（只换夹具与证据引用）",
        "不得让夹具自带 PRD/账本副本：它读当前根的已有输入，M6 未就绪只由 milestone 指向表达"
      ],
      "steps": [
        {
          "n": 1,
          "action": "跑 M6 夹具负例并断言退出 2 与首行拒绝码",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md 2>&1 | {python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); sys.exit(0 if lines and lines[0].startswith('E_MILESTONE_NOT_READY') else 1)\"",
            "expect_exit": 0
          },
          "do": "跑 M6 夹具负例并断言退出 2 与首行拒绝码",
          "intent": "green",
          "expect": "外层退出 0：内层 `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` 退出 2 且 stdout 首行是 `E_MILESTONE_NOT_READY`（M6 已收口走冻结分支，码不变；AC-59/AC-60）"
        },
        {
          "n": 2,
          "action": "关系层回归（夹具路径与 M1 的 C-05 不变）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_drawing_relations",
            "expect_exit": 0
          },
          "do": "关系层回归（夹具路径与 M1 的 C-05 不变）",
          "intent": "green",
          "expect": "tests.test_drawing_relations 全绿（AC-59/AC-60）"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "C-01 在 M1 收口后变成退出 0",
          "C-02 通过但夹具路径变了导致 M1 的 C-05 失效"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-43",
          "REQ-44"
        ],
        "ac_refs": [
          "AC-59",
          "AC-60"
        ]
      },
      "touches": [],
      "declarations": {
        "writes": [
          {
            "path": "tests/fixtures/relations/",
            "reason": "夹具目录整体改造：新增自足 root，旧夹具只留标注"
          }
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**",
    "prd/**",
    "drawings/**",
    "ledger/**",
    "reqdiscuss/**"
  ],
  "handover": [
    {
      "module": "drawing",
      "to_drawing": "DRW-0002",
      "to_task": "T01",
      "capability_ref": "DEC-01/rev11（0001 与 0002 同名模块的自持声明）"
    },
    {
      "module": "scope_drift",
      "to_drawing": "DRW-0002",
      "to_task": "T02",
      "capability_ref": "DEC-01/rev11（0001 与 0002 同名模块的自持声明）"
    },
    {
      "module": "prd",
      "to_drawing": "DRW-0002",
      "to_task": "T08",
      "capability_ref": "DEC-01/rev11（0001 与 0002 同名模块的自持声明）"
    },
    {
      "module": "ledger",
      "to_drawing": "DRW-0002",
      "to_task": "T09",
      "capability_ref": "DEC-01/rev11（0001 与 0002 同名模块的自持声明）"
    },
    {
      "module": "ledger_core",
      "to_drawing": "DRW-0002",
      "to_task": "T09",
      "capability_ref": "DEC-01/rev11（0001 与 0002 同名模块的自持声明）"
    },
    {
      "module": "dsh_bridge",
      "to_drawing": "DRW-0002",
      "to_task": "T06",
      "capability_ref": "DEC-01/rev11（0001 与 0002 同名模块的自持声明）"
    },
    {
      "module": "ledger_core",
      "to_drawing": "DRW-0003",
      "to_task": "T01",
      "capability_ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle#01"
    },
    {
      "module": "drawing",
      "to_drawing": "DRW-0003",
      "to_task": "T04",
      "capability_ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle#01"
    },
    {
      "module": "checklist",
      "to_drawing": "DRW-0003",
      "to_task": "T05",
      "capability_ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle#01"
    },
    {
      "module": "drawing_codes",
      "to_drawing": "DRW-0003",
      "to_task": "T03",
      "capability_ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle#01"
    },
    {
      "module": "ownership",
      "to_drawing": "DRW-0003",
      "to_task": "T04",
      "capability_ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle#01"
    },
    {
      "module": "declarations",
      "to_drawing": "DRW-0003",
      "to_task": "T06",
      "capability_ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle#01"
    },
    {
      "module": "prd_revision",
      "to_drawing": "DRW-0003",
      "to_task": "T06",
      "capability_ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle#01"
    },
    {
      "module": "prd",
      "to_drawing": "DRW-0004",
      "to_task": "T04",
      "capability_ref": "operator@2026-11-02:thaw-handover#REQ-75"
    },
    {
      "module": "drawing_relations",
      "to_drawing": "DRW-0005",
      "to_task": "T02",
      "capability_ref": "operator@2026-11-02:thaw-0005#REQ-69"
    },
    {
      "module": "sources",
      "to_drawing": "DRW-0005",
      "to_task": "T03",
      "capability_ref": "operator@2026-11-02:thaw-0005#REQ-70"
    },
    {
      "module": "prd_checks",
      "to_drawing": "DRW-0005",
      "to_task": "T03",
      "capability_ref": "operator@2026-11-02:thaw-0005#REQ-70"
    }
  ],
  "confirmation": {
    "by": "supervisor",
    "at": "2026-11-17T23:59:00+08:00",
    "capability_ref": "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override",
    "drawing_hash": "1376eebda80dc2a91d391c7caf75316b7d72ef3227f8c890df3fd7a33b3af84b"
  }
}
```
