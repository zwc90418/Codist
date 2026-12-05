# 事故记录：code-bundle 的通道事实过期，导致评审独立性判不出来

- 时间：2026-11-29 10:35:05，`E_SUPERVISOR_WAKE_INVALID`，reason = `E_CAPABILITY: /reviewer/independence_declared`（第二次，agy worker 轮）。
- 机制：`review_schema._bundle_run_id` 从 `code_facts.arch_check.output` 与 `tests.gates[].output` 里的
  `run/workers/<run_id>/...` 路径反推「评审对应的 worker run」；`worker_channel_from_context` 要求这个 run 与
  当前 dispatch 的 `dispatch.started.runner.run_id` 一致，否则返回 None → 独立性判不出 → 验收被拒。
- 现状：`dispatch/DRW-0047/T03/code-bundle.json` 仍是第一轮（D-76b40da9 / run 7731525…）那份，
  后续几轮「零代码改动」都沿用了它，于是 run 全对不上。
- 处置：第六轮指引要求 worker 把 bundle 的门禁输出改成任务目录下的稳定证据路径（`dispatch/DRW-0047/T03/run/C-0x.out`），
  同步 `code_facts.dispatch_id` 与 `at`；`files`/`diff_hash`/`changed`/`declared` 逐字不动，并自验一遍重建比对。
- 观察：bundle 的通道事实本应每轮随派工刷新；这条属于 code 工人的合同执行偏差，也是工具侧可以兜的地方
  （bundle 的 run 绑定只在同一轮内自洽）。收口后与「评审产物 DACL」一并处置。
