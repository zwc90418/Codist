drawing_hash: 6cc8388d29650e66656d7c7df60e2d41a481131d89c1f0acfb75198cbb72e00d
at: 2026-11-26T03:58:00+08:00
# 干跑结论：无缺口

rev2 只做一件事：把 `REQ-11` 的两条人工判据 `AC-17` / `AC-45` 写进 `T02.traces.ac_refs`，并在 `T02.expected` 里补一句
「交接除单测外须产出 `dispatch/DRW-0030/T02/manual-ac17-ac45.md`」。任务数、`steps[].run.cmd`、`must_not`、禁写集、
`scope.req_refs`、模块表、pin 全部未动，因此没有新的缺口需要处置；rev1 干跑的 5 条缺口（三个 `planned` 模块转正、
`AC-17`/`AC-45` 归本图、`lease.json` 落仓外、`not_consumed` warn、注册占位）处置不变，仍然有效。

## 我确认没问题的点

- `drawing_hash` 已随 rev2 变化（`6cc8388d…`），`revision` 为 `2`；`arch` pin 仍 rev42，`--stage list` 未报 `E_ARCH_PIN_HASH`。
- `T02.traces.ac_refs` 现为 `AC-17`、`AC-45`、`AC-206`；`AC-206` 的 c3/c4 绑定没有丢。
- `--stage list` 仍只剩 `E_PLACEHOLDER_MISSING`（注册时落 `reviews/DRW-0030.rev2.placeholder.json`）与
  `W_ARTIFACT_UNUSED_EXEMPT`（T04 的 `not_consumed`，收口轮消费）。
- 这是为了消 `closure check --milestone M9` 的 `E_MILESTONE_NOT_READY AC-17/AC-45: 没有被任何已注册图的任务 traces.ac_refs 认领`
  ——分工写在派工书里不算，写进 `traces` 才算（OPS-LOG §53.2 第 3 条 / D-CH28）。
