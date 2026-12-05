# DRW-0056/T02 · R38 施工合同（里程碑 delta 的孤儿 REQ：修 #2，并让 #3 转绿）

本班职责：修 #2 `test_delta_confirmed_milestone_round_trip`，并让它解锁的 #3
`test_delta_coverage_needs_prior_evidence` 一起转绿。其余 3 项冻结。
图纸：`DRW-0056` rev4。仓库根：`F:\codist`。

**先读裁定书**：`dispatch/DRW-0056/T02/investigation-r37-result.md` 的第 2 项
（逐项表 #2 + 详细段“2．删除 M3 后用里程碑 ID 查需求”）与
“统一处置建议”第 3、4 条。**按它执行。**

## 0. 环境（照抄）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
```

不设 `TEMP`/`TMP` 会看到几十个 `PermissionError [WinError 5]` 假错误。

## 1. #2 的根因与要修的不变量

根因（裁定书原话）：`doc_facts._milestone_delta_to_state`（约 L259–309）把已确认计划
转成按里程碑 id 索引的 `base_s`，然后用 `old_rm = base_s` 去遍历——**纯删除**时
`target_mids=[]`、`all([])` 恒真，被删里程碑名下仍留在候选 PRD 的 REQ 就成了没人认领的孤儿，
结果错误地变成 `provable=True, gaps=[], blocking=[]`。

不变量（写进报告）：
**被删里程碑名下的 REQ，若在候选计划里没有被重新归属，就必须成为阻断缺口（`provable=False`）**；
只有该 REQ 同时从候选 PRD 消失、或在候选计划里被改派到别的里程碑时，才不产生缺口。

修法要点（按裁定书）：
1. 从**已验基线**的 `requirement_milestone` 取被删里程碑的原属 REQ 集（不要用候选的里程碑 id 去撞 REQ 集合）。
2. 与候选 PRD 的 REQ 取交集。
3. 去掉在候选计划里已重新归属的 REQ。
4. 每个剩余 REQ 同时写入 `gaps` 与 `blocking`，`provable=False`。

保留原判据：悬空 `after`、重复里程碑 id、纯删除 M3 时只影响相关图纸的既有断言一律照旧。

## 2. #3 为什么在这班一起绿

`test_delta_coverage_needs_prior_evidence`（约 1901 行）走的是同一条 `to_state.provable` 路径。
上一班已验证：前驱链发布那一层改动已经越过了它原本的首红，现在卡住的正是 #2 的这个缺陷。
**所以在 #2 修对之后，#3 必须跟着绿**；若 #3 仍红，说明 #2 没修对或还有第二个缺口，不要收工。

## 3. #2 方法里首红之后的暗礁（必须一并接回）

裁定书「统一处置建议」第 4 条点名：`test_delta_confirmed_milestone_round_trip` 在首红之后
（约 2650、2658、2929 行）仍在调用**已被删除的私有入口**：

| 旧入口 | 应接回 |
|---|---|
| `_milestone_delta_facts` | `doc_facts.milestone_delta_facts` |
| `_item_digests` | `review_checks.item_digests` |
| `_hop_objects_status` | `doc_delta.hop_objects_status` |

要求：传入**已验数据**与现行节点形状，**原有数值断言与反例断言一条都不能少**。
这是“夹具接回公开入口”，必须在报告里逐行说明改了哪几行、原有断言如何保留。

## 4. 冻结：这 3 项必须保持原样红

| 测试 | 现状 |
|---|---|
| `test_delta_prior_replay_requires_historical_facts`（#6） | 红（等材料预检那班） |
| `test_document_fact_boundaries`（#7） | 红 |
| `test_missing_raw_does_not_mask_exec_conflict_or_io_error`（#8） | 红 |

判据：本班结束时 `tests.test_doc_review_run` 必须是 **3 失败、0 错误**，
失败名字逐行等于 `dispatch/DRW-0056/T02/baseline-r38-frozen.txt`。
若你先让其中某项变绿，是越界，请在报告里说明并回退。

## 5. 硬规矩

1. 不动账本、图纸、ARCH、`reviews/`；不 commit；不跑 `codist.arch register`。
2. 不碰 0058/T03 在途文件：`cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。
3. **不许改断言迁就实现**（#8 的断言修订是下一班的事）。唯一例外是 §3 的入口接回，逐条列明。
4. 保留全部负例语义：缺链、篡改、非 clear、来源替换、I/O 故障仍必须拒绝，不许因本次改动变 current。
5. `doc_facts` 是**零 I/O 事实层**：本次改法不得引入读盘、Path、账本或反向依赖
   （`tests.test_doc_review_run.DocReviewRun.test_document_fact_boundaries` 会查，但它本班冻结为红——
   所以你自己要用 AST 复读一遍确认没加 I/O，并在报告里贴结论）。
6. 每项最多试 2 次；不绿写 `blocked-r38.md`（哪个函数哪条规则、试过什么、下一步）。
7. 不开宿主 Goal / Stop-Hook；写完报告即结束。

## 6. 收口判据

| 判据 | 要求 |
|---|---|
| #2、#3 | 全绿 |
| `tests.test_doc_review_run` | 3 失败、0 错误，名字与 `baseline-r38-frozen.txt` 逐行相同 |
| `tests.test_m6_review` | 66 项 OK |
| 5 组关联回归 | 93 项 OK |
| `git diff --check -- src/codist tests` | exit 0 |

## 7. 报告（`dispatch/DRW-0056/T02/report-r38.md`）

1. 结论一行：#2/#3 是否绿、3 项冻结点是否原样。
2. #2 改法：从哪里取被删里程碑的 REQ 集、怎么排除已改派、gaps/blocking 怎么填（贴关键代码行号）。
3. 反例表：纯删除仍留 PRD → 阻断并点名 REQ-03；同退 → 不产生缺口；改派 → 不产生缺口。
4. §3 三条入口接回的逐行说明。
5. `doc_facts` 零 I/O 自查结论（AST 复查）。
6. 明确：未改账本/图纸/ARCH/reviews、未 commit、未碰 0058/0059、除 §3 外未改断言。
