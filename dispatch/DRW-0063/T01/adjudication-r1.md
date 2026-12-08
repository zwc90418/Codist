# DRW-0063/T01 修复轮督导核验与累计收尾裁定

## 结论

官方派工 `D-efca8bcb31ab408ba63e4488a1d02f76` / run `ed9d7c4d261144cd93bbc39201baedf8` 已正常交回 `propose_pending`。worker 轮内 r1 发现并修复两条 P1；r2 因 delta 结构门拒绝在未改旧行新增 F-03 而返回 failed，无正式报告。督导独立复跑门禁与动态探针通过，**准许进入累计 baseline @2；当前尚未验收**。

## 评审链

| 轮次 | 报告/回执 | 结论 | 说明 |
|---|---|---|---|
| r1 | `reviews/D-efca8bcb31ab408ba63e4488a1d02f76.json` | fail | F-01 P1：显式其他修订的裸激活仍推迟 commit；F-02 P1：历史无归属 skip/resume 仍推迟 commit |
| r2 | `dispatch/DRW-0063/T01/review-result-2.json` | failed | `input_incomplete`；delta 在未改旧行新增 F-03 被结构门拒绝，无正式报告 |

r2 的 F-03 没有 canonical 报告可核验，不猜测内容、不视为已关闭；正式累计 baseline @2 必须覆盖最终字节。

## 督导复跑

- C-32..C-40、98 项聚焦、wake 三触发器、startup 11 项、ARCH rev73、DRW-0063 rev1、plan check：全部退出 0。
- `tests.test_plan_segments` 仍为 B25 既有 1 条失败、7 处引用，未新增。
- projection 332 行；resume 301、wake/loop 各 400，六个冻结文件 SHA-256 全部匹配。
- 账本 full verify、规则、编译、tracked diff check 全绿。
- 原 DRW-0062 三条 P1 探针均不再复现：三条 commit 都推进到 t+3，完整历史与投影的 attempt/proposal_id 一致。
- r1 两条新 P1 的精确回归通过：其他修订裸激活不延迟 commit；历史无归属 skip/resume 不延迟 commit。

证据：`dispatch/DRW-0063/T01/supervisor-evidence/gate-results.json`、`integrity-results.json`、`original-drw0062-p1-probe.json`、`r1-fix-probes.out`。

## 累计收尾合同

1. 归档 worker r1/r2 请求/回执与当前增量包；增量包只作轮内证据。
2. 相对 HEAD `7bb6c0b714efac747ad8978c3d2d16dc494a6783` 重建七文件 declared、三文件 changed 累计包；undeclared 必须为空。
3. 以 supervised `task.activated` 退役本次已结束 attempt，再登记累计包并派官方只读收尾轮。
4. 正式累计 @2 必须为 `mode=baseline`；仅 pass/pass-with-notes 且开放 P0/P1=0 时，才允许 worker 写 done 并由常驻督导受理。
5. 若正式累计 @2 出现任何新 P1，执行 DRW-0063 硬止损：**不得再开 DRW-0064 同模块补丁图**，转操作员决定是否提前 M10C 收敛地基。

授权依据：`operator@2026-12-05T10:09-05:00:m10-drw0062-final-p1#DRW-0063`。
