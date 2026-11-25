drawing_hash: 1cb122a5db4d6a33dd9abeae160c9a9b1b811ec5c4b7a4e2f12618a1591bb4b5
at: 2026-11-26T03:45:00+08:00
# 干跑结论：有缺口
## 缺口清单

1. [P1] **三个新域模块尚未落盘**：`supervisor_judge` / `supervisor_authority` / `supervisor_converge` 在 ARCH rev41 登记为 `planned`，本图是它们的首个施工图；T01–T05 落盘后必须由督导单开 ARCH 修订转 `existing`，否则 `09-closure` 报 `E_ARCH_MODULE_UNMAPPED`。
2. [P1] **`REQ-11` 的两条人工判据不在本图**：`AC-17` / `AC-45`（会话交接）按分工归 `DRW-0030`，本图只证 `AC-16`（判断接口离线可替换）与 `AC-13`（空转不落账、一 tick 一动作）。若两张图都漏，收口时 `REQ-11` 会缺 case。
3. [P2] **`AC-13` 的 `supervisor dry-run --ticks 1` 与 `AC-16` 的 `tests.test_supervisor_judge` 都是新入口**：它们的命令必须真的可执行，不许用「逻辑等价」代替。
4. [P2] **交付物无人消费（warn，接受）**：T05 的 `not_consumed`，消费方是 M9 收口批的 `BLOCK_*` 复核。
5. [P2] **评审占位缺失（注册动作本身）**：`E_PLACEHOLDER_MISSING`，注册后落 `reviews/DRW-0029.rev1.placeholder.json`。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环（改为收口批动作）：与 rev36–rev40 同口径——施工期 `W_ARCH_PLANNED_MATERIALIZED` 告警、转正前不 register 不收口；本图落盘后由督导出 ARCH rev43+ 逐一转正。本图不自行改 ARCH。 |
| 2 | 已闭环（分工写进 `scope` 与禁写集）：本图 `scope` 明确只认 `AC-16` 与 `AC-13`，`AC-17`/`AC-45` 由 `DRW-0030` 的交接任务证；两图都已注册，收口时按 `REQ-11` 的四条 AC 对表核。 |
| 3 | 已闭环（写进 `steps[].run`）：T01 的第一条证据就是 `{python} -m codist.supervisor dry-run --ticks 1` 与 `{python} -m unittest tests.test_supervisor_judge`，与 PRD 的 `AC-13`/`AC-16` `verify` 逐字一致。 |
| 4 | 接受为 warn：T05 的集成交付物由收口批的 `BLOCK_*` 复核消费。 |
| 5 | 已闭环：注册流水线同批写占位并登记 `REVIEW-DEBT`。 |

## 我确认没问题的点

- 5 个任务 `depends_on` 无环（T01 → T02 → T03 → T04 → T05），`entry=T01`；12 条 AC case 全部落到具体任务。
- `scope.req_refs=[REQ-178, REQ-179, REQ-08, REQ-11]`；`AC-204` 五条、`AC-205` 五条、`AC-13`、`AC-16` 的命令与 PRD rev40 逐字一致。
- `architecture.arch` 钉 `ARCH-0001` rev42（`5c93037d…`）；声明的 4 个模块 id 全部在 ARCH 里（3 个 `planned` + `supervisor` 为 `existing`）。
- 禁写集含 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/` 与三份治理文件；四禁区判据（PRD 代签授权串、ARCH 禁区、缩范围/免 P2/调上限、二次 argue）逐条落到 T02/T03 的 `must_not`。
- `--stage list` 实测：除 `E_PLACEHOLDER_MISSING`（处置 5）与 `W_ARTIFACT_UNUSED_EXEMPT`（处置 4）外，其余检查码全 0。
