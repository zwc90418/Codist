drawing_hash: 1ef33fdf3fafe05959f1915b3b6b87be1c678c4ecc7755725ee76ec7069ad75e
at: 2026-11-26T03:46:00+08:00
# 干跑结论：有缺口
## 缺口清单

1. [P1] **三个 planned 模块待落盘**：`supervisor_lease`（`io`）/`supervisor_handover`（`domain`）/`supervisor_adhoc`（`service`）在 ARCH rev42 仍为 `planned`；本图落盘后须由督导单开 ARCH 修订转 `existing`（同一口径：施工期告警、转正前不收口）。
2. [P1] **`AC-17` / `AC-45` 是人工判据**：`REQ-11` 的这两条交接验收由本图的 T02 兜住，但它们是 `kind=manual` 的步骤，收口时必须留人工记录（谁交给谁、为什么、接班者能否读回判断摘要），不能靠单测冒充。
3. [P2] **租约落在仓外**：`lease.json` 必须写 `$CODIST_HOME/runtime/<项目>/`，不得进工作树——这是本图与「一个事实一个权威」不冲突的关键；写进 `must_not` 01。
4. [P2] **交付物无人消费（warn，接受）**：T04 的 `not_consumed`，消费方是 M9 收口轮。
5. [P2] **评审占位缺失（注册动作本身）**：`E_PLACEHOLDER_MISSING`，注册后落 `reviews/DRW-0030.rev1.placeholder.json`。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环（改为收口批动作）：本图 T01–T03 落盘三个模块后，督导在收口批统一转正；本图不自行改 ARCH。 |
| 2 | 已闭环（写进 T02 的 `done_when` 与报告要求）：T02 除单测外必须产出 `AC-17`/`AC-45` 的人工执行记录（`dispatch/DRW-0030/T02/manual-ac17-ac45.md`），收口批按它核。 |
| 3 | 已闭环：`must_not` 第 1 条写明 `lease.json` 落 `$CODIST_HOME` 下的仓外运行时目录；测试夹具用临时 `CODIST_HOME`，不长驻真仓。 |
| 4 | 接受为 warn：T04 的集成交付物由收口轮消费。 |
| 5 | 已闭环：注册流水线同批写占位并登记 `REVIEW-DEBT`。 |

## 我确认没问题的点

- 4 个任务 `depends_on` 无环（T01 → T02 → T03 → T04），`entry=T01`；`AC-206` 四条与 `AC-207` 四条命令与 PRD rev40 逐字一致。
- `scope.req_refs=[REQ-180, REQ-181]`；`REQ-11` 的 `AC-17`/`AC-45` 只在 T02 的兜底里出现，不重复认领。
- `architecture.arch` 钉 `ARCH-0001` rev42（`5c93037d…`）；4 个模块 id 全部在 ARCH 里（3 个 `planned` + `supervisor` 为 `existing`）。
- 禁写集含 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/`；`must_not` 覆盖「`worker`/`reviewer`/旧 `epoch` 一律拒」「交接不得停机重启循环」「`adhoc` 不得账外私派」「确认前主队列不动」。
- `--stage list` 实测：除 `E_PLACEHOLDER_MISSING`（处置 5）与 `W_ARTIFACT_UNUSED_EXEMPT`（处置 4）外，其余检查码全 0。
