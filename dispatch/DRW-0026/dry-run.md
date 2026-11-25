drawing_hash: cc82851aaaf1aacc88c31caf0b99100a78169729e5c921cb71a78f17dba37e7b
at: 2026-11-26T04:20:00+08:00
# 干跑结论：无缺口

rev2 只改模块边界：把 T02 的 L4（`stage=close` 推导 + 七类受账聚合 + 清债清单渲染）从 `ledger_query` 挪到
ARCH rev44 新登记的 `ledger_close`（service，planned），并重钉 ARCH rev44。任务数（3）、`task_id`、三条
`steps[].run.cmd` 与 `expect_exit`、`scope.req_refs`、禁写集全部未变，因此没有新缺口。

rev1 干跑的 4 条缺口处置仍然有效（容量墙→rev42 增 `ledger_query`、pin 落后→重钉、`not_consumed` warn 接受、注册占位已在注册时落盘）；
rev1 第 1 条处置里「L4 也放 `ledger_query`」这一半，由本版纠正为 `ledger_close`——这不是新缺口，是同一条处置的落地修正。

## 我确认没问题的点

- `drawing_hash` 已随 rev2 变化（`cc82851a…`）、`revision` 为 `2`；`arch` 钉 rev44（`8f859d3f…`，与 `arch/REGISTRY.json` 最新一条一致）。
- 模块表 4 条：`ledger_view`（existing）、`ledger`（existing）、`ledger_query`（existing，现只做 L3）、`ledger_close`（planned，只做 L4）。
- 三条 `run.cmd` 与 rev1 逐字一致（`AC-195` 的 c1/c2/c3 各归 T01/T02/T03）。
- `--stage list` 仍只剩 `E_PLACEHOLDER_MISSING`（注册 rev2 时落占位）与 `W_ARTIFACT_UNUSED_EXEMPT`（T03 的 `not_consumed`）。
- 触发链完整：`DRW-0026/T02/report.md`（blocked + PROPOSE: repair + `run/arch-check-over400.out` 实测 542 行）→
  ARCH rev44（seq 454）→ 本版 → 重开 T02 repair。
