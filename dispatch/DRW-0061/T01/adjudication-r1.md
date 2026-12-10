# DRW-0061/T01 重构轮督导核验与累计收尾裁定

## 结论

官方派工 `D-3b496117184f4e459c0c4c1b70f9e41b` / run `c0ac633405084bc1b581e959f00bdcfb` 已正常交回 `propose_pending`。worker 轮内 r1/r2 各发现并修复新 P1，r3 正式报告为 `pass-with-notes`，开放 P0/P1/P2/P3 均为 0。督导独立复跑与三条原反例均通过，**准许进入累计包正式 @2；当前尚未验收**。

## 独立评审链

| 轮次 | 报告 | 结论 | 开放 P0/P1 |
|---|---|---|---:|
| r1 | `reviews/D-3b496117184f4e459c0c4c1b70f9e41b.json` | fail | 2 |
| r2 | `reviews/D-3b496117184f4e459c0c4c1b70f9e41b-r2.json` | fail | 1 |
| r3 | `reviews/D-3b496117184f4e459c0c4c1b70f9e41b-r3.json` | pass-with-notes | 0 |

r3 报告 SHA-256 `5472c3e796da73f3d0e0b935e55cddd017209e471b28dd5735738fd5938fd587`，唯一 finding F-05 已 resolved。三份回执均绑定本次 dispatch/run/task/round，canonical completed 回执覆盖 r1 的 duplicate delivery 拒绝回执。

## 督导复跑

- C-26..C-31、98 项聚焦、wake 三触发器、startup 11 项、W-01/W-02、ARCH rev73、DRW-0061 rev1、plan check：全绿。
- `tests.test_plan_segments` 仍为 B25 既有 1 条失败、7 处 `current.jsonl` 引用，未新增。
- 新投影模块 253 行，resume 301 行；wake/loop 各 400 行且字节冻结；resume 测试、supervisor、authority 均冻结。
- 账本 full verify、规则检查、编译、tracked/untracked diff check 全绿。
- T06 正式 P1 不再复现：重开 seq 纳入因果，commit 到重开时点，投影后活动图为 DRW-0061，terminal attempt 可绑定。
- 原 P2 commit 延迟为 0 秒；C-24 observed_at 正反例通过。
- 真实账本 head 1859 的投影核验：活动图 DRW-0061 rev1，原 dispatch/run terminal attempt 保持可绑定。

证据：`dispatch/DRW-0061/T01/supervisor-evidence/gate-results.json`、`integrity-results.json`、`probe-results.json`、`actual-ledger-projection.json`。

## 累计收尾合同

1. 保留 worker r1–r3 报告与回执；旧增量 bundle `1cdcdb59a87b6457b0475c9787a518278ff60c47eac66b1bc1303cf6b743260f` 归档，不再作为放行依据。
2. 相对 HEAD `7bb6c0b714efac747ad8978c3d2d16dc494a6783` 重建七文件 declared、四文件 changed 的累计包；undeclared 必须为空。
3. 以 supervised `task.activated` 退役本次已结束 attempt，再登记累计包并派官方只读证据收尾轮。
4. 正式累计 @2 必须为 `mode=baseline`；仅 pass/pass-with-notes 且开放 P0/P1=0 时，才允许 worker 写 done 并由常驻督导受理。
5. 若正式累计 @2 出现任何新 P1，执行 DRW-0061 硬止损：停止同模块补丁链，呈交操作员决定，不得继续堆特例。

授权依据：`operator@2026-12-05T07:19-05:00:m10-t06-arch-refactor#DRW-0061`。
