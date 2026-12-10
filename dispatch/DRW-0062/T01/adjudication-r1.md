# DRW-0062/T01 修复轮督导核验与累计收尾裁定

## 结论

官方派工 `D-f5e38052d2e64737bb51778975a8b8bc` / run `02048677d53842cdb8a3f43b1e674139` 已正常交回 `propose_pending`。worker 轮内 r1/r2 各发现并修复一条 P1；r3 因 delta 结构门拒绝在未改旧行新增 F-03 而返回 failed，无正式报告。督导独立复跑全部门禁并通过原 DRW-0061 P1 探针，**准许进入累计 baseline @2；当前尚未验收**。

## 评审链

| 轮次 | 报告/回执 | 结论 | 说明 |
|---|---|---|---|
| r1 | `reviews/D-f5e38052d2e64737bb51778975a8b8bc.json` | fail | F-01 P1：裸任务因他图关闭归属目标图时，遗漏关闭事件 |
| r2 | `reviews/D-f5e38052d2e64737bb51778975a8b8bc-r2.json` | fail | F-01 resolved；F-02 P1：裸任务显式另一修订时遗漏原激活注册 |
| r3 | `dispatch/DRW-0062/T01/review-result-3.json` | failed | `input_incomplete`；delta 在未改旧行新增 F-03 被结构门拒绝，无正式报告 |

r3 的 F-03 没有 canonical 报告可核验，不能猜测其内容或把它当已关闭；正式 cumulative baseline @2 必须覆盖最终字节。

## 督导复跑

- C-32..C-37、98 项聚焦、wake 三触发器、startup 11 项、ARCH rev73、DRW-0062 rev1、plan check：全绿。
- `tests.test_plan_segments` 仍为 B25 既有 1 条失败、7 处引用，未新增。
- projection 298 行；resume 301、wake/loop 各 400，六个冻结文件 SHA-256 全部匹配。
- 账本 full verify、规则、编译、tracked/untracked diff check 全绿。
- 原 DRW-0061 P1 探针不再复现：首次激活进入因果，commit 到 t+3，投影恢复原 terminal attempt。
- 真实账本 head 1872 投影保持 DRW-0062 rev1 与原 dispatch/run 可绑定。

证据：`dispatch/DRW-0062/T01/supervisor-evidence/gate-results.json`、`integrity-results.json`、`original-drw0061-p1-probe.out`、`actual-ledger-projection.json`。

## 累计收尾合同

1. 归档 worker r1–r3 请求/回执与当前增量包；增量 bundle `553b22685c9f2675d1c8a0747353f6caa0f906ae7ee6aeba0810a35599f23685` 仅作轮内证据。
2. 相对 HEAD `7bb6c0b714efac747ad8978c3d2d16dc494a6783` 重建七文件 declared、三文件 changed 累计包；undeclared 必须为空。
3. 以 supervised `task.activated` 退役本次已结束 attempt，再登记累计包并派官方只读收尾轮。
4. 正式累计 @2 必须为 `mode=baseline`；仅 pass/pass-with-notes 且开放 P0/P1=0 时，才允许 worker 写 done 并由常驻督导受理。
5. 若正式累计 @2 出现任何新 P1，执行 DRW-0062 硬止损：停止同模块补丁链并呈交操作员，不得继续堆特例。

授权依据：`operator@2026-12-05T09:02-05:00:m10-drw0061-final-p1#DRW-0062`。
