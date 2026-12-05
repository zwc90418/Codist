# DRW-0056/T02 · R37 施工合同（前驱链重放：修 #1 #3 #4 #5 #6）

本班职责：按独立调查裁定书修好 5 个文档测试，其余 3 个（#2 #7 #8）留给下一班。
图纸：`DRW-0056` rev4。仓库根：`F:\codist`。

**先读裁定书**：`dispatch/DRW-0056/T02/investigation-r37-result.md`。
它给了每项的根因、不变量、最小实现要点与副作用。**按它执行**；若你认为裁定有错，
在报告里写明理由并停下该项，不要自己另起一套设计。

## 0. 环境（照抄）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
```

不设 `TEMP`/`TMP` 会出现几十个 `PermissionError [WinError 5]` 假错误（沙箱拒绝写系统临时目录）。

## 1. 本班 5 项（必须转绿）

| # | 测试 | 裁定要点 |
|---|---|---|
| 1 | `test_conflicting_same_rev_prior_bindings_rejected` | `merge_prior_chain`/`_merge_direct_claim` 只比 raw/facts/exec SHA/author，**没比链侧完整报告**；只在 `brief` 上冲突的两份声明被合成一个节点。改为比较 `canonical_bytes(report)` 的规范序列化/SHA，冲突 → `E_REVIEW_RECORD_STALE`，零派发 |
| 3 | `test_delta_coverage_needs_prior_evidence` | **主根因**：入口先 `verify_node(rev2)` 才发布 `state["chain"]`（约 1740/1744/1747 行），于是 `_ensure_anc` 取不到声明 → `_verify_edge` 在 1646 行返回 False → 笼统报“来源元数据残缺”。**在第一次 verify 之前把同一份 chain 放进本操作 state** |
| 4 | `test_delta_equivalent_repin_with_valid_task_traces` | 同上入口修复；`_norm_evidence` 要保留已验上游材料与原始来源，沿历史 pin 解析 |
| 6 | `test_delta_prior_replay_requires_historical_facts` | 同上入口修复；历史重放必须按 `exec.prior_source` 拿到原包 A，沿 `origin_by_pair` 追到原始 clear 证据，只有末跳 `cur_changed` 才允许同摘要例外 |
| 5 | `test_delta_middle_hop_changed_slice_only` | 早跳的 `missing_subscribed_item` 被 `prove_hops` 压成通用 `unverifiable`，1699 行再映射成 `prior_evidence_unverifiable`。**只**在 `prove_hops` 确认原因来自相邻 pin 的分支返回 `pins_unverifiable`；不要交换 1690/1692 的全局优先级 |

关键不变量（写进报告）：**节点只有两种合法形状** —— 富节点（有 `report`/`ref`/`verified`/`origin_by_pair`，
经 `verify_node` 产出）与中间版材料视图（无报告，只证明材料）。需要来源报告时**不得**用薄节点补字段冒充。

## 2. 首红之后同一方法内已知的暗礁（必须一并处理）

裁定书 **§统一处置建议 第 4 条** 点了名：这些方法在首红之后还会撞上已删除的私有入口与计数问题：

1. `test_delta_confirmed_milestone_round_trip`（#2，**本班不修它的红线**）与
   `test_delta_prior_replay_requires_historical_facts`（#6，**本班要修**）的后续段落仍在调用
   已不存在的私有入口：`_milestone_delta_facts`、`_item_digests`、`_hop_objects_status`。
   #6 涉及的（约 5017–5032 行）必须接回 `doc_facts.milestone_delta_facts` /
   `review_checks.item_digests` / `doc_delta.hop_objects_status`，**保留原有数值与反例断言**。
   #2 的那几处（约 2650/2658/2929 行）留给 R38，**不要动**（动了会改 #2 的红绿状态）。
2. 摘要计算次数：`setdefault(rev, item_digests(...))`（约 1617、1670 行）在缓存命中时仍会求值，
   1041 行还单独算中间版。要求：**按操作复用同一份摘要缓存、按需计算**；
   #6 方法里“普通两版各 1 次、多跳三版各 1 次”的计数必须成立。
3. 不得为了过测试新增跨操作缓存、新证明协议、新收据字段（裁定书明确“更便宜的根治方案”就是零新增）。

## 3. 冻结：这 3 项必须保持原样红

| 测试 | 现状 |
|---|---|
| `test_confirmed_milestone_round_trip`（#2，名为 `test_delta_confirmed_milestone_round_trip`） | 红 |
| `test_document_fact_boundaries`（#7） | 红 |
| `test_missing_raw_does_not_mask_exec_conflict_or_io_error`（#8） | 红 |

判据：本班结束时 `tests.test_doc_review_run` 必须是 **3 失败、0 错误**，
且失败名字逐行等于 `dispatch/DRW-0056/T02/baseline-r37-frozen.txt`。
若你先修好其中某项并让它变绿——不是好消息，是越界，请在报告里说明并回退到红（或停下来问督导）。

## 4. 硬规矩

1. 不动账本、图纸、ARCH、`reviews/`；不 commit；不跑 `codist.arch register`。
2. 不碰 0058/T03 在途文件：`cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。
3. **不许改测试断言来迁就实现**（#8 的断言修订是下一班的事，本班不许先改）。
   唯一例外：本班若需要在 #6 方法里接回被删的私有入口，那是“夹具接回公开入口”，
   必须逐行说明改了什么、原有断言一条没少。
4. 保留全部负例语义：缺材料、篡改、非 clear、来源替换、I/O 故障一律仍是拒绝，
   不许因为“链提前发布”就让它们变 current 或通过。
5. 每项最多试 2 次；不绿写 `blocked-r37.md`（卡在哪个函数哪条规则、试过什么、下一步）。
6. 不开宿主 Goal / Stop-Hook；写完报告即结束。

## 5. 收口判据

| 判据 | 要求 |
|---|---|
| 5 项目标 | 全绿 |
| `tests.test_doc_review_run` | 3 失败、0 错误，名字与 `baseline-r37-frozen.txt` 逐行相同 |
| `tests.test_m6_review` | 66 项 OK |
| 5 组关联回归 | 93 项 OK |
| `git diff --check -- src/codist tests` | exit 0 |

## 6. 报告（`dispatch/DRW-0056/T02/report-r37.md`）

1. 结论一行：5 项是否全绿、3 项冻结点是否原样。
2. 逐项：根因 → 改法（文件:行）→ 证据。
3. 专节写“链发布时点”改成了什么、为什么不会让薄节点冒充富节点（附反例：缺链仍拒）。
4. 专节写 `item_digests` 计数怎么变成“按需一次”，以及 #6 的计数断言实测值。
5. 明确：未改账本/图纸/ARCH/reviews、未 commit、未碰 0058/0059、未改任何断言（除 §4.3 例外并逐条列明）。
