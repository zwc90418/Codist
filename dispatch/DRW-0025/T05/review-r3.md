**结论：`fail`。** 已确认验收不再复跑 red，静默计数也能跨 `WakeService` 恢复；但历史失败证据和账本漂移各有一处未满足原判据。四份 `31..34-*.out` 的 SHA-256 均与处置报告一致。本轮只读，未跑测试、未改文件、未写账本。

**P1-1｜未关闭：red 不复跑，但矛盾的退出码仍可放行。** `src/codist/supervisor_wake.py:321` 在 red 分支核验后直接 `continue`，只有 green 进入实跑，C-01/C-02 不再互相冲突。问题在 `src/codist/supervisor_wake.py:72`：退出码取自报告、日志或收据；对 `.out` 本身只验哈希和 mtime，不核对其中的 `actual_exit`。本任务证据确有该字段（`dispatch/DRW-0025/T05/run/01-C-01.out:4`）。若 `.out` 写 `actual_exit: 0`，外部记录写 `1`，哈希与文件一致且时间合格，现有逻辑仍会推进，不会唤醒 `red_evidence_missing`。这不满足 C-01 的“因终态分流尚未落地……而失败（AssertionError，非 ImportError）”（`drawings/DRW-0025.md:1420`）。

**P1-2｜未关闭：漂移判定仍会漏拦本任务、误拦其他任务。** 指定的 note、arch、review 事件已放行，本任务 `task.*`、同 `dispatch_id` 和活动图纸 pin 变化也有拦截。反例在 `src/codist/supervisor_wake.py:38`：`proposal.*` 一律靠载荷中的 `drawing_id/task_id` 归属，而合法 `proposal.decided` 只有 `proposal_id`、决定和理由，没有这两个字段（`src/codist/ledger_shapes.py:244`）。因此，对本任务提案的裁决会被当成无关事件。反方向上，明确带有其他任务 `task` 的 `grant.issued`（`src/codist/ledger_shapes.py:258`）又会命中 `src/codist/supervisor_wake.py:40` 的默认拒绝。两者都直接违反本轮“按与本任务相关的事实判定”的要求。

**P2-1｜通过。** `src/codist/supervisor_wake.py:125` 按目标任务读回 `run/supervisor/stall.json`；第二次回收时从磁盘计数加一，达到 2 即唤醒 `E_PROGRESS_STALE`（`src/codist/supervisor_wake.py:267`）。`tests/test_supervisor_wake.py:565` 的断言覆盖首次计数落盘、新建服务、第二组静默唤醒，并确认只派过两组，没有派第三组。

```json
{"verdict":"fail","p0":0,"p1":2,"p2":0,"p3":0}
```