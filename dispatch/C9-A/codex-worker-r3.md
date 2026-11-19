C9-A 第 3 轮已同步两处基线镜像。`docs/capability-baseline.json:2757` 的总数改为 393，`tests/test_code_capability_trace.py:44` 更新了冻结摘要并补记 C8-C 来源。冻结测试仍会检测注入的假能力。

指定测试改前有 2 项失败，改后 22 项全部通过，`git diff --check` 也通过。证据见 `dispatch/C9-A/run/15-trace-before.out:26` 和 `dispatch/C9-A/run/15-trace-after.out:26`。本轮只改了两个受跟踪文件，全局差异还包含前两轮的改动。

`STATUS: blocked`。PowerShell 执行策略拒绝加载 `codex.ps1`，按约定停止重试。三轮汇总见 `dispatch/C9-A/report.md:1`，生成 `codex-r3.md` 的外层复审命令见 `dispatch/C9-A/blocked.md:3`。