drawing_hash: ae1c2c620927f52af33ad90b58a9cb6bdd7a123c9fefde0bdf9d75eefeeff3bb
at: 2026-11-26T03:25:00+08:00
# 干跑结论：有缺口
## 缺口清单

1. [P1] **两个 `planned` 模块要真正落盘**：`supervisor_preview`（`service`）与 `supervisor_brief`（`io`）在 ARCH rev42 里仍是 `planned`，本图是它们的首个施工图；施工完成后必须由督导单开 ARCH 修订转 `existing`，否则 `09-closure` 会报 `E_ARCH_MODULE_UNMAPPED`。
2. [P2] **`supervisor_wake` 的接缝只能调用不能改**：`task_guidance` 增量拼装要接进既有派发路径，但 `supervisor_wake.py`（351 行）属 `DRW-0025` 的已收口范围，本图任务只许调用其公开函数；若确需加钩子，走 `DRW-0025` amend 而不是在本图里改它。
3. [P2] **交付物无人消费（warn，接受）**：T04 的 `not_consumed`，消费方是 M9 收口轮的收尾核验。
4. [P2] **评审占位缺失（注册动作本身）**：`E_PLACEHOLDER_MISSING`，注册后落 `reviews/DRW-0028.rev1.placeholder.json`。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环（改为收口批动作）：本图 T01/T03 落盘 `supervisor_preview` 与 `supervisor_brief` 后，由督导在 M9 收口批一次性转正为 `existing`（与 rev36–rev40 同一口径：施工期告警、转正前禁止 register 与收口）。本图不自行改 ARCH。 |
| 2 | 已闭环（写进禁写集与 `must_not`）：T01/T02 只调用 `supervisor_wake` 的公开函数，不得修改其源码；若需钩子，在报告里写成「需要 DRW-0025 amend」并停手，不在本图内改。 |
| 3 | 接受为 warn：T04 的集成交付物由收口轮消费；本图注册不因它阻断。 |
| 4 | 已闭环：注册流水线同批写占位并登记 `REVIEW-DEBT`（`owner=supervisor`、`due=2026-12-31`）。 |

## 我确认没问题的点

- 4 个任务的 `depends_on` 无环（T01 → T02 → T03 → T04），`entry=T01`；`kind` 为 3 个 `build` + 1 个 `integration`。
- `scope.req_refs=[REQ-175, REQ-177]`、`traces.ac_refs` 覆盖 `AC-201`（5 case）与 `AC-203`（4 case）；9 条 case 命令与 PRD rev40 逐字一致。
- `architecture.arch` 钉 `ARCH-0001` rev42（`5c93037d…`），与 `arch/REGISTRY.json` 最新一条一致；声明的 4 个模块 id 全部在 ARCH 里（2 个 `planned` + 2 个 `existing`）。
- 禁写集含 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json` 与 `dispatch/briefs/`（后者是本图新纳入的 worker 禁写目录）。
- `--stage list` 实测：除 `E_PLACEHOLDER_MISSING`（处置 4）与 `W_ARTIFACT_UNUSED_EXEMPT`（处置 3）外，其余检查码全 0。
