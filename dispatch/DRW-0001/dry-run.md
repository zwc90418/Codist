# DRW-0001 图级干跑记录

REQ-44 要求：图纸签署前必须有一次干跑，记录按图归档，且早于 `confirmation.at`。

| 轮次 | 图纸 | 时间 | 方式 | 结果 |
|---|---|---|---|---|
| 1 | rev1 | 2026-10-22 09:5x | codex 只读图、只说计划 | 报 3 处自相矛盾，改 rev2 |
| 2 | rev2 | 2026-10-22 20:06–20:15 | codex 在隔离副本真实现 T01 | 六步全过、246 测试；报 1 处真缺口，改 rev3 |
| 3 | rev3 | 2026-10-22 20:2x | 三路独立评审 | 17 条，改 rev4/rev5 |
| 4 | rev7 | 2026-10-22 21:0x | 三路独立评审（带定性） | 19 条，改 rev8 + PRD rev3 |
| 5 | rev8 | 2026-10-22 21:2x | 三路独立评审 | 18 条，改 rev9 + PRD rev4 |

原始记录：`dispatch/DRW-0001/T01/`（派工与 worker 回执）、`dispatch/DRW-0001/T01/review*/`（评审原文）。

**本轮（rev9）签署前的干跑结论**：rev8 被三路都判"不能直接派工"，卡点集中在 rotate 顺序、T01/T04 任务顺序、X-02 自相矛盾。rev9 已逐条处置；处置清单见提交 `codist: PRD rev4 + drawing rev9`。

## r3 派工干跑（rev18 → rev19）

T01 rev18 在独立 DSH 会话里真跑了一遍（`dispatch/DRW-0001/T01/r3/README.md`）：C-00…C-07、C-09、C-10、W-02/03/04 全过，**C-08 与 C-11 卡住**。原因不是实现错，是图纸与 PRD 都缺一块：

| 缺口 | 处置 |
|---|---|
| `tests/test_prd_register.py` 只删 `current.jsonl`、保留 `HEAD.json`，在新语义下等于篡改；而它属于 `prd`，T01 手上只有 import_only | PRD rev7 补 REQ-51 的前缀属主规则；rev19 把 `prd` 的属主给 T01，并把夹具改成删整个 `ledger/` |
| 四条读账本的命令把结构损坏漏成 3「内部错误」或 traceback | PRD rev7 新增 REQ-54；rev19 由 T01（prd）、T04（plan）、T06（drawing/milestones）分别补出口，T06 交一条覆盖四条的收据 |
| DSH 会话新建只在 `docs/DSH-BRIDGE.md` 里，没有需求也没有收据 | PRD rev7 新增 REQ-55；rev19 新增 T07，交付物落在主路径 `src/codist/dsh_bridge.py` |

