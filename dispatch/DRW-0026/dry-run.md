drawing_hash: 57f911f0e42ab19f1073617758a8b6719bd12c1f656e2e0458894ba8c2299c4e
at: 2026-11-26T02:58:00+08:00
# 干跑结论：有缺口
## 缺口清单

1. [P1] **容量墙（真缺口，已由 ARCH 修订解决）**：`src/codist/ledger_view.py` 实测 **400/400 行**、零余量，`ledger_store.py` 499/499、`ledger_shapes.py` 439/443；`REQ-169` 的四项过滤 + 紧凑摘要 + 归档收据路径 + L3/L4 投影无处安放。草稿首版把三件事全压在 `ledger_view`，施工时只能靠折叠语法或削既有行为。
2. [P1] **上游 pin 落后**：首版钉 `ARCH-0001 rev41`（`faddc8a8…`），而本轮先后出了 rev41（新增 judge/authority/converge）与 rev42（新增 `ledger_query`），注册时必须钉现行版。
3. [P2] **交付物无人消费（warn，接受）**：T03 的终态集成交付物 `not_consumed`，消费方是 M9 收口轮（`stage=close` 的 L4 台账），本图注册不因它阻断。
4. [P2] **评审占位缺失（注册动作本身）**：`E_PLACEHOLDER_MISSING` —— 注册后须落 `reviews/DRW-0026.rev1.placeholder.json`，并入 M9 收口前的 astra 复核批次。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：督导出 **ARCH rev42**（`arch.registered seq=446`）新增 `ledger_query`（`component=ledger`、`layer=service`、`planned`），草稿同轮重排——`ledger_query.py` 承接四项过滤、紧凑摘要与归档收据路径、L3 历史投影与 L4 收口清债投影；`ledger_view.py` 只保留 `--tier 3|4` 投影入口与 canonical 渲染转发；`ledger.py` 保留 `query` / `view --tier 3|4` CLI 入口。三个任务数、`steps[].run.cmd`、`scope.req_refs`、禁写集全部未变。 |
| 2 | 已闭环：重钉 `ARCH-0001` rev42（`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`），正文导语、§1 范围表、§4 风险表同步；`--stage list` 的 `E_ARCH_PIN_HASH` 归零。 |
| 3 | 接受为 warn：豁免理由是「T03 的集成交付物由 M9 收口轮的 L4 台账消费」，本图不因此阻断；收口轮若仍未消费，再升级处理。 |
| 4 | 已闭环：注册流水线同批写 `reviews/DRW-0026.rev1.placeholder.json`，`REVIEW-DEBT` 记一条（`owner=supervisor`、`due=2026-12-31`）。 |

## 我确认没问题的点

- 3 个任务 `depends_on` 无环（T01 → T02 → T03），`entry=T01`。
- `scope.req_refs=[REQ-169]`、`traces.ac_refs=[AC-195]`；三条 case 的 `run.cmd` 与 PRD rev40 `AC-195` 的 `verify.cases` 逐字一致（`c1`/`c2`/`c3` 各归 T01/T02/T03）。
- 禁写集含 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/ docs/plan.milestones.json docs/MILESTONES.draft.md dispatch/**/dry-run.md reviews/**/*.placeholder.json`。
- 未自创 ARCH 未登记的模块 id：`ledger_query` 已在 rev42 登记为 `planned`。
- `--stage list` 实测：除 `E_PLACEHOLDER_MISSING`（本条处置 4）与 `W_ARTIFACT_UNUSED_EXEMPT`（本条处置 3）外，其余检查码全 0。
