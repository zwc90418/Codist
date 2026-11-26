# 本班职责：L1 投影超了 1 KiB 契约 1 个字节，把整条派工链挡住了

## 现象（机器督导实跑）

`DRW-0027/T01` 已走完整闭环：dispatch → worker → 自评审 → `task.completed`(seq 494) → `task.accepted`(seq 496) → `task.activated T02`(seq 497)。
这是 M9 第一次由督导自主验收通过一个任务。紧接着准备 T02 的派工提示词时被挡：

```
supervisor.wake.rejected  BLOCK_WORKER_CONTEXT: L1 exceeds the 1 KiB dispatch contract (1025 bytes)
```

实测 `ledger_view.build_tier(root, 1)` = **1025 字节**，内容如下（一字不差）：

```json
{"active_drawing":{"id":"DRW-0027","rev":1},"blocked_codes":[],"current_task":{"attempt":0,
 "goal":"对齐既有禁写集、ADR 等价、impact@2 回退与注册归档证据（REQ-171 / AC-197 c1,c3,c4,c5）",
 "id":"T02","state":"current"},
 "forbidden":["arch/**","dispatch/**/dry-run.md","docs/MILESTONES.draft.md","docs/plan.milestones.json",
 "docs/prd-contract-baseline.json","drawings/**","ledger/**","prd/**","reqdiscuss/**","reviews/**",
 "reviews/**/*.placeholder.json","src/codist/channel_adapter.py","src/codist/drawing.py",
 "src/codist/drawing_archive.py","src/codist/dry_run.py","src/codist/impact_cone_inputs.py",
 "src/codist/review_placeholder.py","src/codist/slice_digest.py","src/codist/worker.py"],
 "milestone":"M9","pins":{"arch":{"arch_id":"ARCH-0001","hash":"5c93037d…","revision":42},
 "prd":{"hash":"54fae0af…","id":"PRD-0001","rev":40}},
 "self_review":{"ambiguous":2,"limit":3,"rounds":null},"stage":null}
```

`worker._prepare` 的门是硬契约：`if len(l1) > 1024: raise WorkerError(_CONTEXT, ...)`。

## 根因判断

`forbidden`（19 条路径 ≈ 420 字节）与 `current_task.goal`（≈ 60 字节）是 L1 里最占位的两块，
而 `worker._code_context`（Authority 段）**已经**按图纸的 `declarations`/`architecture` 生成了 worker 需要的上下文。
也就是说：L1 现在承担了「摘要 + 明细」，明细应当归 Authority，摘要只留身份与状态。

**注意**：1 KiB 是契约（PRD/AC 定的），**不许**把它改大；要改的是 L1 的内容编排。
**也不许**丢信息：worker 的提示词里必须仍然能看到完整的禁写集与当前任务目标（可以在 Authority 段补齐）。

## 必须达成（可执行判据）

1. 对 `DRW-0027` (T01/T02/T03)、`DRW-0028` (T01–T04)、`DRW-0029` (T01–T05)、`DRW-0030` (T01–T04) 的**每一个任务**
   （用该任务作为 `current_task` 构造事实），`ledger_view.build_tier(root, 1)` 都 **≤ 1024 字节**，
   并且 `worker.prepare(...)` 不再抛 `BLOCK_WORKER_CONTEXT`。
2. 提示词文本里**仍然包含**：完整禁写集（逐条可读）、当前任务 `id`/`state`/目标、PRD/ARCH pin、drawing id+rev、milestone。
   信息从 L1 移到 Authority 也算满足——但必须证明「提示词全文里还在」。
3. 既有测试不许放宽；`tests/test_worker_contract.py`、`tests/test_ledger_query.py`、
   `tests/test_layers.py`（分层：`ledger_view` 属 service，不能拉 cli 层）全绿。
4. 证据里给出：每个任务构造后的 L1 字节数表 + 一次真实 `worker.prepare` 的 `prompt` 长度与关键片段摘录。

## 写集与行数（硬）

- `src/codist/ledger_view.py`：**396/400**（只剩 4 行）
- `src/codist/worker.py`：**400/400**（0 行余量；如需在这里补 Authority 字段，必须等量替换/压缩别处，**不许**超 400）
- `tests/test_worker_contract.py` / 任一既有测试模块（新增用例）
- 禁改：`dispatch/**`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/**`、`tests/support.py`、`tests/test_layers.py`、`run/**`
- 如果结论是「必须新增模块」→ **停手 propose(repair)**，不要自己造模块（要走 ARCH 增模块流程）。

## 证据命令（落盘 `dispatch/M9/L1-BUDGET/run/`）

| id | 命令 | 期望 |
|---|---|---|
| C-01 | 全 16 个任务的 L1 字节数探针（脚本落盘输出表） | 每行 ≤ 1024，且打印最大值 |
| C-02 | 对 `DRW-0027/T02` 真实跑一次 `worker.prepare` | 退出 0，打印 prompt 字节数与「禁写集出现在提示词里」的 grep 证据 |
| C-03 | `{python} -m unittest tests.test_worker_contract tests.test_ledger_query tests.test_layers` | 退出 0 |
| C-04 | `{python} dispatch/M9/gates.py --milestone M8 --no-suite` | 13 条全 `exit=0`，末行 `ALL GREEN` |
| C-05 | `{python} -m unittest discover -s tests -t .` | 全绿（基线 `Ran 3768 tests / OK (skipped=3)`） |

**时间纪律**：上一轮同类修复的 worker 在 7200s 墙钟超时、差 60 秒没写报告。
请先把代码与 C-01..C-04 做完，再跑 C-05（约 25 分钟），**跑完立刻写 `report.md`**。

## 硬约束

- 一个事实一个权威：L1 只做「身份与状态摘要」，明细归 Authority，不许两处各写一份互相漂移。
- 不许改 `worker._prepare` 里那条 1 KiB 判断的阈值、不许把它降级成 warning。
- 不许删既有 L1 字段的语义（可以搬家，不可以丢）。
- 施工期间不写 Git；自评审 `scripts/review.py --model gpt-6.2-astra` 到 P0/P1/P2 清零再写报告。

## 报告

`dispatch/M9/L1-BUDGET/report.md`：`STATUS / CHANGED / EVIDENCE(C-01 表 + C-02 片段) / RULING(四条判据) / REVIEW / NEXT`。
