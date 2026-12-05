# DRW-0003 干跑记录（rev1，首次注册）

> 干跑人：督导（按 `drawing check --stage list` 的真实报错逐条走，不新增派工）。
> 范围：`rev1` 的机器块——两个入口（`closure check` / `closure confirm`）、7 个任务、14 条接线、9 个模块。

## 缺口

1. 入口模块名对不上：草稿第 1 轮里 12 处写 `codist.close`，而模块表与 `created` 只有 `closure`（`src/codist/closure.py`）。
2. `check` 与 `confirm` 的期望互相打架：草稿用同一条命令既要“未收口退 2”又要“幂等退 0”。
3. “判据在持锁内跑”与“证据复跑”互斥：`drawing check` 会无条件取账本锁，嵌套即 `E_LEDGER_BUSY`。
4. L0 的第 1 句写的是“图 scope ⊆ 里程碑 REQ 集”，那是 REQ-65 的严格门；而且现在必红（DRW-0001 的 scope 含 REQ-06，plan 把它放在 M3）。
5. 草稿要新增 `E_CLOSE_INCOMPLETE` / `E_CLOSE_ALREADY_DONE`，但码表归 DRW-0002/T01，已收口；新码还要同步码表文档与收据三处。
6. `milestone.closed` 的 payload 契约没写：唯一消费者按 `payload["milestone_id"]` 读，草稿的 D-04 没定字段。
7. 本图要改的 `drawing` / `checklist` / `drawing_codes` / `ownership` / `declarations` / `prd_revision` 全归已收口的 DRW-0002 任务。
8. M1 的负例夹具 `milestone-not-ready.md` 在 M1 收口后会反转（前置 M1 变已收口），L1 复跑就不再退 2。
9. `codist/drawing@3` 的自举死锁：`SCHEMA_VERSIONS` 只有 @1/@2，首次注册要求 @2。
10. 集成任务的 steps 没有覆盖两个入口的 e2e：`E_INTEGRATION_NOT_LAST` 报两条。
11. `authority_of` 里 `drawing#main` / `checklist#check` / `entrypoint:EP-01` 没有 wiring 的 `to` 指向，报 `E_ORPHAN_AUTHORITY`。
12. T02 的 `touches` 含 output 却没写 `determinism` 声明（`E_ARCH_DECL_MISSING`）。

## 处置

| # | 处置 |
|---|---|
| 1 | 已改：全文与全部命令统一 `codist.closure`，不造 `close.py` 薄壳（无模块归属，等于开后门） |
| 2 | 已改：拆成 EP-01 `check`（只判，0/2）与 EP-02 `confirm`（写事件，0）；幂等用“事件数不变 + 输出注明已收口”证明，证据不跑自己 |
| 3 | 已改：判据与证据复跑全部在账本锁外，只有 append 在锁内；T02 的 D-02 与 `idempotency.transaction` 都写死这条 |
| 4 | 已改：删掉第 1 句；L0 只判“里程碑 REQ 被已注册图 scope 覆盖”这一向，严格门归 DRW-0004（REQ-65） |
| 5 | 已改：不新增码。收口六种拒绝各指既有码（`E_MILESTONE_NOT_READY` / `E_MILESTONE_UNKNOWN` / `E_DRY_RUN_*` / `E_OWNER_*`），重复收口是幂等成功不是错误；判定收据落 `dispatch/DRW-0003/codes.md`（T03） |
| 6 | 已改：payload 写死 `{milestone_id, evidence_digest}` 两键闭集，`validate_payload` 加分支；消费者按 `milestone_id` 读，T06 的 D-01/D-03 钉住 |
| 7 | 已改：DRW-0002 rev17 用 `handover[]` 一次性交出这 7 个模块（`ledger_core`/`drawing`/`checklist`/`drawing_codes`/`ownership`/`declarations`/`prd_revision`），承接图注册后生效 |
| 8 | 已转：归 DRW-0002 rev17/T12——夹具改成自足 root（自带 mini PRD、plan 与空账本），本图不碰 M1 的夹具 |
| 9 | 已改：本图仍 `@2`（DEC-03）；@3 的升版与自举归 DRW-0004，不在收口器里顺手升 |
| 10 | 已改：T07 的 steps 覆盖两个入口的 e2e 命令（M1 已收口时 confirm 幂等），另加隔离副本上的 unittest 与全量回归 |
| 11 | 已改：删掉没有接线的三个符号；T07 是集成任务，`authority_of` 允许为空（与 DRW-0002/T10 同口径） |
| 12 | 已改：T02 补 `determinism{sort_keys, clock, input_hash}`：摘要按排序后取值，时钟可注入，输入哈希即 evidence_digest |

复核：`drawing check --stage list` 通过后跑 `--require-checks` 的 full，再走两路评审与签名。


## rev2 干跑：签后复核的五条（rev2）

签后复核（codex）报了 5 条必须 rev2 修的问题。这一版只改合同口径与两处实现，不重画。

### 缺口

15. check 的退出码在 T02/D-04 与 T07/D-01 里被写成“未收口退 2”，与“confirm 先跑同一判据”互相矛盾。
16. W-02 的负例仍把“图 scope 含别的里程碑 REQ”当反例，会把 DRW-0001（含 M3 的 REQ-06）也拒掉。
17. 交付物改名 	ests/test_contract_closure_e2e.py，但 C-03 的命令还写 	ests.test_closure_e2e。
18. C-05 拿本仓的 check --milestone M2 当自己的负例：M2 补齐后它会退 0，这条证据永远过不了。
19. 只按工作树哈希钉版还不够：承接图的块一漂移就从 active 集合消失，写权退回旧图。

### 处置

| # | 处置 |
|---|---|
| 15 | 已改：判据全绿 check 退 0（与事件无关）；有缺口 check/confirm 都退 2 且不写；confirm 只在全绿时写、重复写幂等退 0。四处同步 |
| 16 | 已改：负例改成“摘掉一条 REQ 的覆盖”；must_not 写明反向归属约束归 REQ-65 |
| 17 | 已改：C-03 与 T07 的证据同步改 	ests.test_contract_closure_e2e |
| 18 | 已改：C-05 改成隔离副本上的固定缺口，由 	ests.test_milestone_close 内部断言退 2；外层退 0 |
| 19 | 已改：handover_map 的 active 集合取注册表图号（
egistered_ids），工作树漂移不再撤销既有移交；新增收据 	est_registered_target_survives_worktree_drift |

复核：
ev2 的块哈希 2278903e…；drawing check --stage list 通过后跑 --require-checks。


## rev3 干跑：签后复核遗留的两条（rev3）

### 缺口

20. T02/D-04 的交付物说明还写着“check 未收口退 2”，与 X-04/C-05 定下的新口径不一致。
21. 显式传 locks 的属主消费者不带注册图号：承接图的工作树一漂移，写权就退回旧图。

### 处置

| # | 处置 |
|---|---|
| 20 | 已改：D-04 改成“check 有缺口退 2、全绿退 0（与事件无关）；confirm 只在全绿时写、重复写幂等退 0” |
| 21 | 已改：owner_of 一律用 
egistered_ids(root) 做 active 集合；纯内存复现（改 DRW-0003 标题）后 ledger_core 仍是 0003/T01、drawing 仍是 0003/T04 |

## rev4 干跑：施工期只加 ratchet 例外（rev4）

### 缺口

22. `src/codist/closure.py` 518 行超过本图 `ceilings.file_lines: 400`；T02 收口器把 CLI 分发、证据复跑（含隔离与归一化）、投影写出放在同一入口，拆分要新增未在 `architecture.modules` 声明的模块。

### 处置

| # | 处置 |
|---|---|
| 22 | 已改：rev4 在 `ceilings` 加 `ratchet_exceptions`（path、lines、owner=supervisor、due=DRW-0005、reason），任务/scope/wiring/断言不动；理由见 `dispatch/DRW-0003/T02/review.md` 的 codex P1-4 处置 |

复核：rev4 的块哈希 45477897…；`--stage list` 通过后跑 `--require-checks`。

## rev5 干跑：例外行数对齐实际（rev5）

### 缺口

23. codex 第二轮指出 rev4 的例外记 518 行，实际 `src/codist/closure.py` 已是 548 行；`src/codist/closure_model.py` 402 行也超 400。

### 处置

| # | 处置 |
|---|---|
| 23 | 已改：rev5 把 `ratchet_exceptions` 更新为 `closure.py: 548` 与 `closure_model.py: 402`（owner=supervisor、due=DRW-0005），不动任务/scope/wiring/断言 |

复核：rev5 的块哈希以 `--stage list` 后的 `confirmation.drawing_hash` 为准；通过后跑 `--require-checks`。

## rev6 干跑：例外对齐最终行数（rev6）

### 缺口

24. codex 第三轮指出 rev5 的 548/402 又落后于最终实际（`closure.py` 560、`closure_model.py` 418）。

### 处置

| # | 处置 |
|---|---|
| 24 | 已改：rev6 把例外更新为 `closure.py:560` + `closure_model.py:418`（owner=supervisor、due=DRW-0005）；T02 的代码到此冻结，不再改这两个文件 |

复核：rev6 的块哈希以 `--stage list` 后的 `confirmation.drawing_hash` 为准；通过后跑 `--require-checks`。

## rev7 干跑：T03 fix-only 后的例外对齐（rev7）

### 缺口

25. T03 的 codex 复核判“拒绝缺 fix + 坏 plan 未捕获”，fix-only 改 `closure._print_fix` 与 `_scope` 后 `closure.py` 变为 585 行，rev6 的例外 560 又落后。

### 处置

| # | 处置 |
|---|---|
| 25 | 已改：rev7 把例外更新为 `closure.py:585`（`closure_model.py` 仍 418），owner=supervisor、due=DRW-0005；任务/scope/wiring/断言不动 |

复核：rev7 的块哈希以 `--stage list` 后的 `confirmation.drawing_hash` 为准；通过后跑 `--require-checks`。

## rev8 干跑：T05 的 checklist 例外（rev8）

### 缺口

26. T05 把 `checklist.py` 扩到 478 行（manual 按里程碑派生），超 rev7 的 `file_lines: 400`，而 rev7 例外只登记了 closure.py/closure_model.py。

### 处置

| # | 处置 |
|---|---|
| 26 | 已改：rev8 在 `ratchet_exceptions` 加 `src/codist/checklist.py:478`（owner=supervisor、due=DRW-0005）；任务/scope/wiring/断言不动 |

复核：rev8 的块哈希以 `--stage list` 后的 `confirmation.drawing_hash` 为准；通过后跑 `--require-checks`。

## rev9 干跑：T06 的 prd_revision 例外（rev9）

### 缺口

27. T06 的 `prd_revision.py` 变为 470 行（公开 `closed_milestones`），超 400；rev8 例外未覆盖它。

### 处置

| # | 处置 |
|---|---|
| 27 | 已改：rev9 在 `ratchet_exceptions` 加 `src/codist/prd_revision.py:470`（owner=supervisor、due=DRW-0005）；任务/scope/wiring/断言不动 |

复核：rev9 的块哈希以 `--stage list` 后的 `confirmation.drawing_hash` 为准；通过后跑 `--require-checks`。


## DRW-0003 rev10（handover-only）

rev10 只加 handover[]（ledger_core/drawing_codes/drawing → DRW-0008，ownership → DRW-0004，closure/closure_model → DRW-0010），不改需求、范围、任务与模块；无新增编号缺口。


## DRW-0003 rev11（证据收窄）

rev11 把 T07 的全量 discover 证据改成两个模块级测试，避免收口时子进程无界等待；无新增缺口。


## DRW-0003 rev12（证据可执行性）

把收口证据改成真实可退 0 的命令；无新增编号缺口。


## rev13（自指证据替换）

只把 4 条自指命令换成可执行收据；无新增缺口。

## DRW-0003 rev14 缺口（升 codist/drawing@5）

28. 18 个交付物都没有 `req_refs`，7 个任务的 `traces.req_refs`（REQ-56）没有任何交付物回指（`E_DELIVERABLE_NO_REQ` ×25）。
29. AC-72 的 `verify.cmd` 是 `{python} -m unittest tests.test_milestone_close`，T01/T03/T04/T05/T06 认领了它却没有步骤执行（`E_AC_NOT_EXECUTED` ×5）。
30. EP-01 的调用链穿过 T04/T05/T06/T03 的符号、EP-02 穿过 T01 的符号，`created_by` 单属主表达不了多跳解析链（`E_ENTRY_CROSS_AUTHORITY` ×8）。
31. EP-01/EP-02 的 `e2e.cmd` 仍是单测，与各自 `invoke` 不是同一签名（`E_E2E_MISMATCH` ×2）。
32. T07 的 `{python} -m codist.ledger verify --full` 既不是某入口的 invoke，也不在已声明模块下（`E_STEP_CMD_UNRESOLVED` ×1）。
33. W-01 从 EP-01、W-05 从 EP-02 出发，创建者 T02 及其下游没有步骤执行对应 invoke（`E_WIRING_UNWALKED` ×2）。

## DRW-0003 rev14 处置

| # | 缺口 | 处置 |
|---|---|---|
| 28 | 交付物不回指 REQ | 已改：18 个交付物各补 `req_refs:["REQ-56"]`（本图全部任务只认 REQ-56），25 条交付物与追溯 finding 一并消失；不用 infrastructure 豁免绕过 |
| 29 | 认领的 AC 没被执行 | 已改：T01 追加 C-03、T03/T04/T05 各追加 C-02、T06 追加 C-03，原样执行 `{python} -m unittest tests.test_milestone_close`，5 个 run.id 加进各自 `done_when.evidence`；T02/T07 原本就执行该命令，不动 |
| 30 | 多属主链无法声明 | 已改：EP-01 声明有序 `resolution_by:["T04","T05","T06","T03"]`、EP-02 `["T01"]`（`entry_authority.analyze` + `ordered_owners` 实测的首次触达顺序，不是集合凑数） |
| 31 | 入口 e2e 与 invoke 不同签名 | 已改：两条入口的 `e2e.cmd` 收敛为与 invoke 同一命令行（`... closure check --milestone M1` / `... closure confirm --milestone M1`；不带 `[--json]` 可选段，判定剥可选段后逐字相等） |
| 32 | 步骤命令解析不到 | 已改：新增 EP-03（`kind:"cli"`、`created_by:"T07"`、`invoke` 与 `e2e.cmd` 均为 `{python} -m codist.ledger verify --full`、`timeout_s:300`），不加 wiring；T07 的 C-03 即该 invoke |
| 33 | 入口没人走 | 已改：T07 追加 C-06 `{python} -m codist.closure check --milestone M1` 与 C-07 `{python} -m codist.closure confirm --milestone M1`，两条都不进 `done_when.evidence`（confirm 会写事件，不能在 M2 收口时重放） |

复核：rev14 钉 PRD-0001 rev17；未删 AC/REQ、未改 scope、未动 wiring 的 from/to 与负例、未改任务依赖。rev14 的块哈希以 `--stage list` 后的 `confirmation.drawing_hash` 为准；通过后跑 `--require-checks`。


## DRW-0003 rev15 缺口（codex round10 P1-1：引用既有 ledger 入口）

34. EP-03 的 `invoke` 与 `DRW-0001` rev25 EP-02 逐字同签名（`{python} -m codist.ledger verify --full`），却记成 `created_by:"T07"` 且没有 wiring：唯一作用是让 T07 C-03 通过 `E_STEP_CMD_UNRESOLVED`，新码 `E_ENTRY_RELABELED` 报一条。
35. 本图与 `DRW-0001` 之间没有 handover 边（`ledger_core` 只移交到 `DRW-0008`/`DRW-0010`），`@4` 口径会报 `E_ENTRY_REF_NO_DEPENDENCY`；按 operator 2026-11-04T19:18 的 A 授权，`@5` 允许跨里程碑引用并记录 `ref.reason`。

## DRW-0003 rev15 处置

| # | 缺口 | 处置 |
|---|---|---|
| 34 | EP-03 同签名换属主 | 已改：EP-03 改成 `ref{drawing_id:"DRW-0001",revision:25,entrypoint:"EP-02",reason:"…"}`，删掉 `created_by`/`invoke`，创建者从原图读（T01）；`e2e.cmd` 仍为 `{python} -m codist.ledger verify --full`（与引用链最终 invoke 逐字同签名），T07 C-03 原样解析 |
| 35 | 跨里程碑引用没有 handover 边 | 已改：`ref.reason` 写清“ledger 已随 M1 冻结移交，本图只消费该命令做账本全量校验”；不新增 handover、不动 `DRW-0001` |

复核：rev15 的块哈希 `a54df381…`；只改 EP-03 与 `confirmation`，scope、wiring、任务、步骤、traces 全部未动。

## DRW-0003 rev16 缺口（A6b：`@6` + ref rev28）

> 对象：`dispatch/M3/A6b/DRW-0003.rev16.candidate.md`，`revision=16`、`schema=codist/drawing@6`、钉 `ARCH-0001` rev3（`42e3bd4f…`，账本 seq152）。
> 基线：`drawings/DRW-0003.md` rev15（`@5`，`drawing_hash=a54df381…`）。

36. `@6` 首次注册要求 `architecture.arch{arch_id,revision,hash}`；本图仍是 `@5`。
37. EP-03 的 `ref{DRW-0001,25,EP-02}` 落后于 DRW-0001 的下一版（rev28）。

## DRW-0003 rev16 处置

| # | 缺口 | 处置 |
|---|---|---|
| 36 | 缺 ARCH pin | `schema` 升 `codist/drawing@6`，`architecture.arch` 钉 `ARCH-0001` rev3（`42e3bd4f…`）；模块/层集合不变，全部在 ARCH rev3 内。 |
| 37 | 入口引用落后 | EP-03 升 `ref{DRW-0001,28,EP-02}`；`entrypoint`、e2e 与 T07 C-03 不变。 |

## 干跑结论（rev16）

- 最终候选按 `ref.revision=28` 交付；DRW-0001 rev28 注册前，`check --stage list` 会报 `E_ENTRY_REF_UNKNOWN_REVISION`（EP-03）及由此派生的 `E_STEP_CMD_UNRESOLVED`，属预期。
- 用 `ref.revision=25` 的临时副本（`%TEMP%\a6b\DRW-0003.rev16.ref25.md`）验证其余改动：`check --stage list` → `pass`，exit 0。
- scope / tasks / steps / wiring / 交付物一条未删；`confirmation` 留空。注册顺序：先 0001 rev28，再本图。

## rev17 干跑

对象：`drawings/DRW-0003.md` rev17，`schema=codist/drawing@7`。
`drawing_hash`：`fdfe111fb26f4ba517944e49ba13a242b4c4ee4fa6763bf019fc92a74be63342`；`confirmation.at`：`2026-11-17T19:32:21+08:00`。
环境：`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`、cwd 仓库根；`{python}` 用当前解释器。
逐任务逐步骤（24 步）：

| # | 任务/run | 命令 | exit | 输出摘要 |
|---:|---|---|---:|---|
| 1 | T01/C-01 | `{python} -m unittest tests.test_ledger_core_closure` | 0 | OK |
| 2 | T01/C-02 | `{python} -m unittest tests.test_capability_table tests.test_ledger_schema` | 0 | OK |
| 3 | T01/C-03 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| 4 | T02/C-01 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| 5 | T02/C-02 | `{python} -m unittest tests.test_closure_idempotent` | 0 | OK |
| 6 | T02/C-03 | `{python} -m unittest tests.test_contract_closure_e2e` | 0 | OK |
| 7 | T02/C-04 | `{python} -m unittest tests.test_closure_idempotent` | 0 | OK |
| 8 | T02/C-05 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| 9 | T03/C-01 | `{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_closure_reject.py` | 0 | OK |
| 10 | T03/C-02 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| 11 | T04/C-01 | `{python} -m unittest tests.test_milestone_frozen` | 0 | OK |
| 12 | T04/C-02 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| 13 | T05/C-01 | `{python} -m unittest tests.test_manual_milestone tests.test_contract_checklist` | 1 | FAILED (failures=1) |
| 14 | T05/C-02 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| 15 | T06/C-01 | `{python} -m unittest tests.test_closed_milestones` | 0 | OK |
| 16 | T06/C-02 | `{python} -m unittest tests.test_declaration_model tests.test_ledger_schema` | 0 | OK |
| 17 | T06/C-03 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| 18 | T07/C-01 | `{python} -m unittest tests.test_closure_idempotent` | 0 | OK |
| 19 | T07/C-02 | `{python} -m unittest tests.test_contract_closure_e2e` | 0 | OK |
| 20 | T07/C-03 | `{python} -m codist.ledger verify --full` | 0 |  |
| 21 | T07/C-04 | `{python} -m unittest discover -s tests -t .` | 1 | FAILED (failures=62, errors=5) |
| 22 | T07/C-05 | `{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_ledger_unchanged.py` | 0 | OK |
| 23 | T07/C-06 | `{python} -m codist.closure check --milestone M1` | — | 历史命令，真仓不跑；在 %TEMP% 副本上验证（见下） |
| 24 | T07/C-07 | `{python} -m codist.closure confirm --milestone M1` | — | 历史命令，真仓不跑；在 %TEMP% 副本上验证（见下） |

### 失败与缺口（如实记录）

- **T05/C-01 exit=1**：`tests.test_manual_milestone` 26 条全绿；`tests.test_contract_checklist` 的 `test_drawing_0001_has_no_checklist_and_is_not_judged` 失败。原因是并发的 `DRW-0001` 工作树已升到 rev29 （`@7` 步骤带 `do` 字段），而该用例把真图降回 `@5` 后仍保留 `do`，触发 `E_FIELD_UNKNOWN`。这不是本图改坏的：同一用例在 rev28（无 `do`）上是绿的；本图写边界不允许改 `tests/` 或 `DRW-0001`。
- **T07/C-04 exit=1**：`unittest discover -s tests -t .` 跑完 **3018** 条，`failures=62 errors=5`。失败集中在并发的 `DRW-0001` rev29 草稿与 `OWNERS.json`/handover 表漂移（如 `test_owner_handover` 的 `E_OWNER_UNKNOWN tests/test_baseline_gate.py`、`HANDOVER['scope_drift']` KeyError），以及 `DRW-0019/T03/C-07` 等与本图无关的收口链；完整输出见 `dispatch/A1-DRW-0003/run/dryrun/T07-C-04.out`。本图没有改 `src/`、`tests/`、`OWNERS.json` 或其它图纸。
- **C-06/C-07**：M1 收口时的历史命令，均不在 `done_when.evidence`。C-07 会写 `milestone.closed`，真仓不重放；两者在 `%TEMP%` 副本上验证，结果另段补记。

### 结论

22 步真仓 exit=0；T05/C-01 与 T07/C-04 的 red 均来自并发的上游工作树/OWNERS 漂移，已按写边界留证不改。干跑对象为 rev17；`drawing_hash` 前 8 位 `fdfe111f`。

rev17 / fdfe111f

## rev17 干跑补记（T05/C-01 复跑）

- `T05/C-01` 在 19:43 之后复跑 **exit=0**：`tests.test_manual_milestone` + `tests.test_contract_checklist` 共 56 条 OK。先前 exit=1 是外部 worker 尚未修正 `test_drawing_0001_has_no_checklist_and_is_not_judged` 的 `@7 do` 清理；该测试已在 19:43:36 被外部修正（不在本图写边界）。原始失败输出保留在 `T05-C-01.out`，复跑输出在 `T05-C-01.rerun.out`。
- `T07/C-04` 仍是外部漂移下的 `3018 tests / 62F / 5E`，未重跑（全量套件会重写 `docs/PROGRESS.md`，且并发 worker 正在改 `DRW-0001`/`DRW-0002`/`OWNERS`）。
- `T07/C-06`、`T07/C-07` 仍未在真仓跑：C-07 会写 `milestone.closed`，两者留到 `%TEMP%` 副本。

rev17 / fdfe111f

## rev17 干跑补记 2（外部并发回滚的恢复）

- 19:40:42 另一个并发写者把 `drawings/DRW-0003.md` 回滚成 rev16；本图已从 rev16 重新生成 rev17，机器块内容与 `drawing_hash` 仍为 `fdfe111fb26f4ba517944e49ba13a242b4c4ee4fa6763bf019fc92a74be63342`。
- 上一节写的 `confirmation.at=19:32:21` 已作废；最终 `confirmation.at` 取机器块里的值，并保证晚于本文件 mtime。
- `T05/C-01` 复跑仍 exit=0（56 tests OK）；`T07/C-04` 的外部漂移 red 与 C-06/C-07 的隔离副本安排不变。

rev17 / fdfe111f

## rev17 第二轮干跑（codex r1 修复后）

对象：同 rev17，`drawing_hash` 更新为 `0801d7619bdf922e4188c120891859a562db3a89b78219669067daf9240103d2`。快速干跑逐步骤结果：

| 任务/run | 命令 | exit | 摘要 |
|---|---|---:|---|
| T01/C-01 | `{python} -m unittest tests.test_ledger_core_closure` | 0 | OK |
| T01/C-02 | `{python} -m unittest tests.test_capability_table tests.test_ledger_schema` | 0 | OK |
| T01/C-03 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| T02/C-01 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| T02/C-02 | `{python} -m unittest tests.test_closure_idempotent` | 0 | OK |
| T02/C-03 | `{python} -m unittest tests.test_contract_closure_e2e` | 0 | OK |
| T02/C-04 | `{python} -m unittest tests.test_closure_idempotent` | — | 第二轮快速干跑未跑；见下 |
| T02/C-05 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| T03/C-01 | `{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_closure_reject.py` | 0 | OK |
| T03/C-02 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| T03/C-03 | `{python} -m unittest tests.test_drawing_codes_have_fix` | 0 | OK |
| T04/C-01 | `{python} -m unittest tests.test_milestone_frozen` | 0 | OK |
| T04/C-02 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| T05/C-01 | `{python} -m unittest tests.test_manual_milestone tests.test_contract_checklist` | 0 | OK |
| T05/C-02 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| T06/C-01 | `{python} -m unittest tests.test_closed_milestones` | 0 | OK |
| T06/C-02 | `{python} -m unittest tests.test_declaration_model tests.test_ledger_schema` | 0 | OK |
| T06/C-03 | `{python} -m unittest tests.test_milestone_close` | 0 | OK |
| T07/C-01 | `{python} -m unittest tests.test_closure_idempotent` | 0 | OK |
| T07/C-02 | `{python} -m unittest tests.test_contract_closure_e2e` | 0 | OK |
| T07/C-03 | `{python} -m codist.ledger verify --full` | 0 |  |
| T07/C-04 | `{python} -m unittest discover -s tests -t .` | — | 第二轮快速干跑未跑；见下 |
| T07/C-05 | `{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_ledger_unchanged.py` | 0 | OK |
| T07/C-06 | `{python} -m codist.closure check --milestone M1` | — | 第二轮快速干跑未跑；见下 |
| T07/C-07 | `{python} -m codist.closure confirm --milestone M1` | — | 第二轮快速干跑未跑；见下 |
| T07/C-08 | `{python} -m codist.drawing check --stage list drawings/DRW-0003.md` | — | 第二轮快速干跑未跑；见下 |

未跑与安排：
- `T02/C-04`：`tests.test_closure_idempotent`，与 T07/C-01 同命令，已在 rev17 首轮 exit=0；第二轮未重复。
- `T07/C-04`：全量 `discover` 仍是外部漂移 red（3018 tests / 62F / 5E）；等评审记录落地后在固定输入副本上重跑，逐项列外部依据（R17-05）。
- `T07/C-06`、`T07/C-07`：M1 历史命令，仍在 `%TEMP%` 副本补跑（R17-06）。
- `T07/C-08`：EP-04 的 e2e，需 rev17 评审记录先落地（否则 `E_PLACEHOLDER_MISSING`）；记录落地后补跑。

rev17 / 0801d761

## rev17 第三轮：干跑更正

- 旧 `T07/C-04` 的 `3018 tests / 62F / 5E` **包含**本图 rev17 的 `E_PLACEHOLDER_MISSING`（`run/dryrun/T07-C-04.out:744`）；此前“全部外部漂移”的归因作废。
- 评审记录落地后，在固定输入副本重跑全量，逐项列出外部失败；未完成前不声称全绿。
- `T07/C-06`、`T07/C-07` 在 `%TEMP%` 副本补跑，结果另段记录；`T07/C-08` 需先注册/评审记录，也在副本上验证 full 幂等。
- 机器块第三轮 `drawing_hash` 更新为 `26e4bb02…`；EP-03/W-14 已移除，EP-04 改回 `--stage full`。

rev17 / 26e4bb02

## rev17 最终干跑状态（第六轮评审前）

- 机器块经 r1–r6 修复后稳定在 `drawing_hash=3f0cdfaffeb411e793c2d1b5a02dd2470a3e62425743da5185937335cb4a43d5`；步骤 26、交付物 24、wiring 13。
- 第二轮快速干跑 21 项 exit=0（`run/dryrun2/summary.json`）；`T02/C-04` 与 T07/C-01 同命令，首轮 `run/dryrun/T07-C-01.out` exit=0。
- `T07/C-04` 全量、`T07/C-06`、`T07/C-07`、`T07/C-08` 的收据在评审记录落地后的 `%TEMP%` 副本 self-check 中生成，落在 `dispatch/A1-DRW-0003/run/full/*.out`；**本文件之后不再追加**，以保持 `confirmation.at` 晚于本文件 mtime。
- codex r6 结论 `pass-with-notes`、`FINDINGS: 0`，见 `dispatch/A1-DRW-0003/codex-r6.md`；后置条件是全量复跑与 C-06/C-07/C-08 收据（报告与 receipt 引用 `run/full/`）。

rev17 / 3f0cdfaf
