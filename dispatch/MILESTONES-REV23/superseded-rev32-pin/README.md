# 作废：按 PRD rev32 / ARCH rev18 评审的三轮记录

这里的文件是**历史**，不是当前结论。作废原因：上游 pin 在本轮施工中变了两次。

- PRD-0001 注册了 **rev33**（账本 seq244，2026-11-16；内容与 rev32 逐字相同，只改 `revision`
  与 `confirmation`）。
- ARCH-0001 注册了 **rev19**（账本 seq245；只把 PRD pin 从 rev32 换到 rev33，组件/模块/层/ADR
  与 rev18 相同）。

所以：

| 文件 | 作废后的用途 |
|---|---|
| `report.md` | 当时（pin 32/18、`registration=pass-with-notes`）的回执；**不再代表当前状态**，现行回执在上级目录 `report.md` |
| `review-task-r1.md` … `-r3.md` | 当时的三轮题面；其中 r1 的 P1/P2 修复**已保留**在定稿文本里 |
| `codex-r1.md` … `codex-r3.md` | 当时的评审结论与 findings；结论（尤其 pin、hold、`registration` 三项）不得引用 |
| `run/05-arch-gate.*` | 当时的 ARCH 门证据（`PRD-0001.rev32__ARCH-0001.rev18`，major + grant）；现行证据已重采在上级 `run/` |
| `run/06`…`09`、`run/10-check-rev32-direction.out` | 当时的自检、schema、编码核对与「退回 rev32 也过不了门」的对照输出 |
| `run/codex-r1..r3.log` | 当时的 codex 会话日志 |

现行证据一律在 `dispatch/MILESTONES-REV23/run/` 与 `dispatch/MILESTONES-REV23/work/`；
现行评审记录是 `reviews/MILESTONES.rev23.review.json`（绑定定稿字节）。
