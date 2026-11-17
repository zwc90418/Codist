# DRW-0004 干跑记录

## 编号缺口

1. 收口与重开的授权边界
2. 预算重开次数

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 授权边界 | 重开必须 capability_ref + 只能加 repair/fix |
| 2 | 重开预算 | 重开次数计入 REQ-39，超预算拒 |

rev1


## DRW-0004 rev2（证据可执行性）

把收口证据改成真实可退 0 的命令；无新增编号缺口。


## DRW-0004 rev3（@4 严判收口）

本稿 schema 升到 `codist/drawing@4`、revision 升到 3，drawing_hash 前 8 位 `975adec8`。22 条 block finding 逐条按真实承载关系关闭：不删 scope、不缩 tasks[].traces、不删交付物、不改 wiring 的 from/to/negative、不改 must_not。

| # | 缺口 | 处置 |
|---|---|---|
| 3 | 交付物没有回指 REQ（8 条 E_DELIVERABLE_NO_REQ /deliverables/j） | T01 D-01 补 REQ-73；T03 D-01 补 REQ-73/74/39，D-02 补 REQ-73/74，D-03 补 REQ-73/74；T04 D-01/D-02/D-03 各补 REQ-75；T05 收据补 REQ-73/74/75。每条都落在 scope.req_refs 内。 |
| 4 | 任务认领的 REQ 没有交付物承载（8 条 /traces/req_refs/k） | 回指后：T01 的 REQ-73 由 plan_model 的终态 fold 承载；T03 的 REQ-73 由收口/冻结链承载、REQ-74 由重开链承载、REQ-39 由 drawing 模块重开入口的预算判定承载；T04 的 REQ-75 由 prd/milestones/plan 三入口的码首行承载；T05 的 REQ-73/74/75 由 e2e 收据承载。 |
| 5 | command 型 AC 没有被本任务步骤执行（5 条 E_AC_NOT_EXECUTED） | T01 加 C-06、T03 加 C-07、T05 加 C-08/C-09/C-10；run.cmd 原样取 AC 的 verify.cmd，expect_exit 0。三条命令在写图纸前各自真跑过并退出 0。 |
| 6 | EP-01 的调用链跨属主（1 条 E_ENTRY_CROSS_AUTHORITY） | 链上 drawing#main、ledger_core#append、drawing_codes#Code 的属主是 T03（created_by），plan_model#load_prd 的属主是 T01；在 EP-01 写 resolution_by=T01，如实表达“解析归 T01、行为归 T03”，不改 created_by 抢属主。 |
| 7 | 干跑记录还停在第 2 稿，证明不了本稿（1 条干跑新鲜度 block） | 本段写明 rev3 与 drawing_hash 前 8 位；新缺口号从原有最大号 2 续到 3，且 3–7 全文唯一，原有 1、2 号一字未改。 |


## DRW-0004 rev4 缺口（第 12 轮：补 `milestones check` 入口，关 `DRW-0002` EP-11）

范围：`DRW-0004` rev4，`drawing_hash` 前 8 位 `3c63285b`。授权是 operator 2026-11-04T20:35
（“派吧，彻底收口M2”）的 A 方案第 1 条：补一条
`EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`kind:"cli"`、`e2e` 同串、
**不新增 wiring**）。下面四条是**先跑 `--stage list`/`audit` 实测报出来的**，不是事后补的清单。

8. `rev4` 是未登记的 `(DRW-0004, 4)`，首次注册必须是 `codist/drawing@5`，rev3 的 `@4` 会被 `E_CHECK_MISSING` 拒（`declarations.register_check`：只有已登记且 hash 相同的版本才只读兼容）。
9. 新 revision 必须钉**最新已注册 PRD**（`prd_revision._check_new_revision_pins_latest`）：rev3 钉 rev16，本轮已是 rev17，不重钉会让 4 条 `traces.prd` 与顶层 `prd` 全部 `E_PRD_HASH_MISMATCH`。
10. 新增 `EP-05` 后，集成任务 T05 必须**原样执行**它的 `e2e`（`E_INTEGRATION_NOT_LAST` 对每条入口的 `(e2e.cmd, e2e.expect_exit)` 做集合包含判定）；这条命令只读，没有账本副作用。
11. `EP-05` 的 `invoke` 与 `DRW-0002` EP-11 逐字同签名，是否触发 `E_ENTRY_RELABELED`？——本图 `modules` 已声明 `milestones`（T04 是 `milestones#main` 的属主），按 `docs/DRAWING-CODES.md` §8.16 的豁免条成立，实测 `audit` 0 条。

## DRW-0004 rev4 处置

| # | 缺口 | 处置 |
|---|---|---|
| 8 | `@4` 不能用于首次注册 | 本稿升到 `codist/drawing@5` 后再注册；`audit`（as_if `@5`）在升级前就是 0 条，没有为过门禁改任何判定口径。 |
| 9 | 新 revision 要钉最新 PRD | 顶层 `prd` 与 T01/T03/T04/T05 的 `traces.prd` 统一重钉 `PRD-0001` rev17（`fbf19548…`，与 `prd/REGISTRY.json`、账本 `prd.registered`、`prd/PRD-0001.md` 四方一致），4 条 `prerequisite` 由 `prd_registered(PRD-0001,16)` 改成 17；这是机械重钉，不改 req_refs/ac_refs。 |
| 10 | 集成任务没跑新入口的 e2e | T05 追加第 9 步 `C-11 = {python} -m codist.milestones check`（exit 0，**只读**，不写 `milestone.closed`），并进 `done_when.evidence` 与 `expected`（X-06）。T05 原有 C-01…C-05/C-08…C-10 的编号、命令、顺序一字未改。 |
| 11 | 同签名入口的换属主判定 | 不写 `ref`：`milestones` 是本图声明的模块、T04 是属主，这条入口是**本图创建**的；实测 `audit` 0、`--stage full --require-checks` 0 → 不需要豁免，也没有新码被绕开。 |

复核：`rev4` 的 `drawing_hash` 前 8 位 `3c63285b`；`check --stage list` / `--stage full --require-checks` 都是 `[]`，
`audit` 0 条；`DRW-0001` 与其它已注册图一字未动。


## DRW-0004 rev5 干跑（REQ-74 三条缺口 + close/reopen + EP-01 真命令）

对象：`DRW-0004` 第 5 稿（`revision: 5`，仍是 `codist/drawing@5`；`@6` 留给 A5）。
候选：`dispatch/M3/A3/DRW-0004.rev5.candidate.md`；`drawing_hash` 前 8 位 `73fd1522`。
本轮**没有**改 `drawings/DRW-0004.md`，也没有写真实账本；候选由督导应用后再注册。

判据映射（REQ-74 / AC-93）：

| 要求 | 落点 | 判据 |
|---|---|---|
| 重开后重新取得写权 | `drawing_checks.reopen_state` + `drawing.drawing_closed` | 最近一次 `drawing.closed` 之后有 `drawing.reopened` → 不冻结；再收口后才重新冻结 |
| 重开只加 repair / fix-only | `drawing_checks.check_reopen` + `E_REOPEN_TASK_KIND` | 新增任务 `kind` 只许 `repair` / `fix-only` |
| 已受理 traces / 断言不可改 | `drawing_checks.check_reopen` + `E_REOPEN_ACCEPTED_CHANGED` | 已受理任务与收口版产物逐字比较（整任务冻结，含 steps/deliverables）；产物缺失或不可信 fail-closed |
| 已交出的模块不能抢回 | `drawing_checks._check_reclaim` + `E_REOPEN_OWNER_RECLAIM` | 收口快照里 `to_drawing != 本图` 且承接图已注册的模块，重开后不再向外移交、也没有新 `handover` 指回本图 + 账本 `operator.override`（scope={drawing_id, module}）即拒 |
| close / reopen 真写事件 | `codist.drawing close/reopen` | `drawing.closed` 带 reason/scope/capability_ref/写权去向；`drawing.reopened` 带 reason/批准人/capability_ref/范围；重开 ≥3 拒 |
| EP-01 不再是 `--help` | 候选 EP-01 与 W-01 | `{python} -m codist.drawing check --stage list drawings/DRW-0004.md`，e2e 同签名，真跑 `check` 业务路径 |

## DRW-0004 rev5 缺口与处置

12. `EP-01` 的 `--help` 只证明 argparse 能启动，没有进入 `check` 业务路径。
13. `drawing_closed` 没把“之后发生过 `drawing.reopened`”算进判定，重开后仍被判冻结。
14. 没有检查器判“重开后只能加 repair/fix-only、已受理 traces 与断言不可改”。
15. “重开的图不能把已交出去的模块抢回来”没有断言。
16. `codist.drawing` 没有真实写入口：REQ-74 的 close/reopen 只能靠测试直接调函数。
17. 本轮候选还没有自己的干跑段（本段补齐，编号续到 12–17）。

| # | 缺口 | 处置 |
|---|---|---|
| 12 | EP-01 弱证据 | 候选把 EP-01 的 `invoke`/`e2e` 与 W-01 的 `e2e` 换成 `{python} -m codist.drawing check --stage list drawings/DRW-0004.md`；它真跑 `check_file` 的 list 路径并退 0，不是 `--help`。 |
| 13 | 重开后仍冻结 | 收口/重开状态改按事件先后判：最后一次重开晚于最后一次收口即恢复写权；新增测试锁正例与反例（另一张图的重开不解冻、再收口重新冻结）。 |
| 14 | repair-only 与已受理不可改 | 新增检查器只读已受理事件与收口 revision 的已注册产物；build 拒、repair/fix-only 过、已受理任务任何字段改动或删除拒；产物缺失 fail-closed。 |
| 15 | 写权回收 | 收口事件记录 `handover` 快照；重开后不再向外移交、也没有指回本图的新 `handover` 即拒；收回还要账本里的 `operator.override`（scope={drawing_id, module}），图内自述不算批准。 |
| 16 | 缺写入口 | 新增 `codist.drawing close` 与重开两个子命令（分别写收口/重开事件，要求 reason/capability_ref；重开另要批准人与范围，≥3 次拒）；CLI 只写 `--root` 指定的账本，测试用临时 root。候选加 EP-06/EP-07 与 W-08/W-09，e2e 指向 `tests/fixtures/close-cycle`，不碰真实账本。 |
| 17 | 干跑段缺失 | 本段写明 rev5、候选路径、`drawing_hash` 前 8 位、判据映射与 12–17 的处置；缺口编号续在 rev4 的 11 之后。 |

复核：`check --stage list dispatch/M3/A3/DRW-0004.rev5.candidate.md --root <仓库根>` → `pass`，exit 0（见 `dispatch/M3/A3/report.md`）。



## DRW-0004 rev6 干跑（@7 迁移 + 5 findings）

对象：DRW-0004 第 6 稿（
evision: 6，schema: codist/drawing@7），drawing_hash 前 8 位
819d0532（完整值由 uild_rev6.py 与 confirmation.drawing_hash 落盘）。

本轮不写账本、不注册；下列命令逐任务逐步骤真跑，原始输出在
dispatch/A1-DRW-0004/run/dryrun/。

| 任务/步骤 | 命令 | exit | 输出摘要 |
|---|---|---:|---|
| T01/C-01 | 	ests.test_task_state_fold | 0 | Ran 3 tests, OK |
| T01/C-06 | 	ests.test_drawing_lifecycle | 0 | Ran 3 tests, OK（AC-92） |
| T01/C-15 | 	ests.test_ownership | 0 | Ran 38 tests, OK（E_OWNER_DUPLICATE） |
| T01/C-16 | c92_probe.py（discover） | 0 | Ran 4 tests, OK（移交/属主/收口后拒派工） |
| T03/C-01 | 	ests.test_drawing_lifecycle | 0 | Ran 3 tests, OK |
| T03/C-07 | 	ests.test_drawing_reopen | 0 | Ran 34 tests, OK（AC-93） |
| T03/C-08 | 	ests.test_drawing_close_cli | 0 | Ran 8 tests, OK |
| T04/C-01 | 	ests.test_expect_code | 0 | Ran 1 test, OK（AC-94） |
| T04/C-15 | 	est_half_ledger_commands_have_coded_refusal | 0 | Ran 1 test, OK（四入口半账本退 2 + 首行码） |
| T04/C-16 | c94_probe.py（discover） | 0 | Ran 3 tests, OK（expect_code 匹配/错码/未声明码） |
| T05/C-01 | 	ests.test_drawing_lifecycle_e2e | 0 | Ran 1 test, OK |
| T05/C-03 | codist.prd check prd/PRD-0001.md | 0 | pass（prd/PRD-0001.md） |
| T05/C-04 | codist.milestones check docs/MILESTONES.draft.md | 0 | pass（M2 草案） |
| T05/C-05 | codist.plan --stdout | 0 | 输出派生进度（未写 docs/PROGRESS.md） |
| T05/C-08 | 	ests.test_drawing_lifecycle | 0 | Ran 3 tests, OK |
| T05/C-09 | 	ests.test_drawing_reopen | 0 | Ran 34 tests, OK |
| T05/C-10 | 	ests.test_expect_code | 0 | Ran 1 test, OK |
| T05/C-11 | codist.milestones check | 0 | pass（只读，未写 milestone.closed） |
| T05/C-12 | codist.drawing close tests/fixtures/.../DRW-9001.md ... | 0 | drawing.closed DRW-9001 rev1 seq=6；映射到临时副本，真夹具未改 |
| T05/C-13 | codist.drawing reopen tests/fixtures/.../DRW-9001.md ... | 0 | drawing.reopened DRW-9001 rev1 seq=7；同一副本 |

缺口与处置：本轮没有新增编号缺口；上一稿的 1–17 号处置仍按原表有效。

命令映射（只影响干跑环境，不改图纸里的步骤命令）：

| 步骤 | 图纸命令 | 干跑等价命令 | 原因 |
|---|---|---|---|
| T05/C-12 | {python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md ... --root tests/fixtures/close-cycle | 同一命令，路径与 --root 换成 %TEMP% 下的 close-cycle 副本 | 直跑会改写真夹具账本；副本只读进、跑完丢弃 |
| T05/C-13 | 同上 reopen | 同上，先在同一副本跑一次 C-12 建出收口态 | reopen 需要已收口态 |

T05/C-02（codist.drawing check --stage list drawings/DRW-0004.md）见下一段：真仓库在评审记录落盘前
没有 rev6 占位，故在带占位的仓库副本上跑；评审记录落盘后真仓库同命令复核。


### rev6 / T05-C-02 复核

{python} -m codist.drawing check --stage list drawings/DRW-0004.md 在带 rev6 占位的仓库副本上
退 0，输出 pass。真仓库此时还没有评审记录，E_PLACEHOLDER_MISSING 是该阶段的预期缺口；
正式评审记录落盘后，真仓库同一条命令再复核（见 
eport.md §5）。

映射：真仓库 → %TEMP% 仓库副本；只在副本里补 
eviews/DRW-0004.rev6.placeholder.json。


### rev6 定稿复跑（F-01/F-02/F-03 修后）

最终 drawing_hash = 76b2796330ceaea868184249a621b31e06a6a795a54fa901069245a3b563dafb
（前 8 位 76b27963）。F-01 把 W-02 的目标改成真实存在的 ledger_core#validate_payload、
W-01 负例改走 codist.drawing 真入口；F-02 在 	ests.test_drawing_lifecycle 增补
“收口后 dispatch.once 拒派工”断言并让 c92_probe 覆盖未注册收口/移交/源码常量；
F-03 在 	ests.test_expect_code 与 c94_probe 改用生产 closure_model 判定 expect_code。

以上 21 个步骤已按最终图纸重跑，逐条 exit 0（原始输出仍在上表同路径，最后写入时间即本次复跑）；
T05/C-02 也在带 rev6 占位的副本上重跑，exit 0（pass）。

历史输出 dispatch/A1-DRW-0004/run/dryrun/T01-C-14.out 是修 F-02 前的预跑：当时 C-14 跑
	ests.test_owner_handover，在“rev6 尚未注册、registry 仍是 rev5”的过渡态下 7 个属主断言失败。
该步骤随后从图纸删除，改用不依赖注册态的 	ests.test_ownership（C-15）与 c92_probe（C-16）；
文件保留作为失败与处置的原始证据，不参与本稿验收。


### rev6 最终定稿（第 2 轮评审后）

最终 drawing_hash = 5c35a5efb87ecea56ff55b75bef2193397908c45975572bbed0adb88db676164
（前 8 位 5c35a5ef）。第 2 轮改动：W-02 负例改为断言 E_SEGMENT_TAMPERED 的
	est_missing_required_key_code_is_segment_tampered；T03/T04 增补 dispatch.py、closure.py、
closure_model.py 的交付物与 REQ 回指；close_drawing 增加“收口任务未受理不得收口”门；
expect_code 补红转绿绕过与 case 收据 ok 两处反例。21 个步骤与 T05/C-02 已按本稿重跑，全部 exit 0。


### rev6 最终定稿（第 3 轮评审后）

最终 drawing_hash = 59377cf1ee3dd8225efd76176d7f8538fc9d0ae1713ef74c51cadaa49b41d413
（前 8 位 59377cf1）。第 3 轮改动：handover_map / owner_of / check_registration
按“里程碑已收口或收口任务已 task.accepted”过滤移交；旧格式 	ask.accepted（无 drawing_id）与
plan_model.task_state 同口径；c92_probe 增加受理前 owner_of 判 E_OWNER_DUPLICATE、
受理后改指承接图的对照；	ests.test_drawing_lifecycle 增加旧格式受理可收口的回归。
21 个步骤与 T05/C-02 已按本稿重跑，全部 exit 0。


### rev6 最终定稿（第 4 轮评审后）

最终 drawing_hash = 6de2cad78e0d517319cd120ee1852ca8574cb66ec4540a40803221f88491dbb4
（前 8 位 6de2cad7）。第 4 轮改动：_settled_sources 对“账本存在但不可验证”fail-closed；
owner_of 的 root 沿 judge_file / declaration_issues / scope_drift.judge 传递，
不再用 cwd 的账本判目标仓库；T03 增补 src/codist/ownership.py 交付物。
c92_probe 增加损坏账本与目标 root 两组反例；21 个步骤与 T05/C-02 已按本稿重跑，全部 exit 0。


### rev6 最终定稿（第 5 轮评审后）

最终 drawing_hash = 888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393
（前 8 位 888d0774）。第 5 轮改动：_settled_sources 用 empty_skeleton 覆盖“只剩 archive”的
账本残留；_global_owner_drift / _check_created_global 把 E_OWNER_DUPLICATE 转成阻断 finding，
不再吞掉全局属主冲突；T03 增补 src/codist/scope_drift.py 交付物。
c92_probe 增加 archive-only 账本反例；21 个步骤与 T05/C-02 已按本稿重跑，全部 exit 0。


### rev6 收据补强（第 6 轮后，hash 不变）

drawing_hash 仍为 888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393
（前 8 位 888d0774）。本轮只补收据：c92_probe.py 增加 ScopeDriftConsumerTest，
经 scope_drift.check 覆盖损坏账本/未收口移交的普通修改、文件 created、目录 created，
断言 E_OWNER_DUPLICATE；并补“M9 已收口时 handover 改指、判 E_SCOPE_DRIFT 而不是冲突”的对照。
21 个步骤与 T05/C-02 已重跑，全部 exit 0。


### rev6 收据补强（第 7 轮后，hash 不变）

drawing_hash 仍为 888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393。
本轮只把 created 两个反例收紧到 _check_created_global 的 line=0 finding：文件用例断言
src/codist/demo/new.py、目录用例断言 baseline 的 src/codist/demo.py，避免被逐文件
_global_owner_drift 的同码兜底掩盖。21 步与 T05/C-02 已重跑，全部 exit 0。
