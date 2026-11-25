<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=src/codist/supervisor_wake.py,tests/test_supervisor_wake.py -->

# 裁定 R5（T05）：两条 P1 的精确修法（照这位评审给的反例改）

复审 r3 全文 `dispatch/DRW-0025/T05/review-r3.md`：`fail`（P0=0/P1=2/P2=0/P3=0）。两条都是**边界精确**问题，
不要扩大改动面。

## P1-1：red 证据要核 `.out` 里的 `actual_exit`，而不只是哈希与 mtime

反例（评审给的）：`.out` 写 `actual_exit: 0`，而报告/日志/收据写 `1`；哈希与时间都对，现有逻辑会放行。
修：

- red 分支解析 `.out` 顶部的 `actual_exit`（本任务证据格式见 `dispatch/DRW-0025/T05/run/01-C-01.out:4`），
  与报告/`gates.log`/收据里的退出码**三方一致**；不一致 → `red_evidence_missing`；
- `actual_exit == 0` 的"失败证据"一律不算数（红步骤必须真的是非零/断言失败）；
- 补用例：`.out` 与记录矛盾 → 不推进；`.out` 写 0 → 不推进。

## P1-2：`proposal.*` / `grant.issued` 的归属判定用错字段

反例（评审给的）：

- 合法 `proposal.decided` **只有** `proposal_id` + 决定 + 理由，没有 `drawing_id/task_id`（`ledger_shapes.py:244`），
  所以现在被当成「无关事件」放行 —— 但它是**本任务提案的裁决**，属于相关事实；
- `grant.issued` 可以带**其它任务**的 `task` 字段（`ledger_shapes.py:258`），现在被默认拒绝 —— 但它与本案无关。

修：

- `proposal.decided` / `proposal.raised` 之类：用 `proposal_id` 去**回查**该提案的 `drawing_id`/`task_id`
  （从账本里的 `proposal.raised` 事件取），能对上本任务才算相关；
- `grant.issued`：按它自带的 `task` 字段判归属，其它任务 → 放行；
- 补两条反例用例：本任务提案被裁决 → 暂停；其它任务 `grant.issued` → 放行。

## 验收

```
py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```
两条 `exit=0`；证据 `run/35..38-*.out`；`report.md` 追加「评审 R3 处置」。仍不发起自评审。
