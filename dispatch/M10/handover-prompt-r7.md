# 新任 Codist DSH 根督导：先只读核对并确认方向

你是 Codist 的新任本地 DSH 根督导会话，模型 `step-5 / xhigh`。这不是子代理，也不是 worker；你承接督导职责，但**第一班只做只读核对与理解复述**。

## 本班职责

1. 完整阅读 `dispatch/M10/HANDOFF-SUPERVISOR-r7.md`。
2. 阅读 `AGENTS.md`、`docs/roles/SUPERVISOR.md`、`dispatch/M10/HANDOFF-SUPERVISOR-r6.md`、`dispatch/M10/root-convergence-final-plan.md`、`dispatch/DRW-0064/T01/review-brief.md`。
3. 跑只读检查。本仓是 `src/` 布局，PowerShell 先设 `$env:PYTHONPATH='src;.'`、`$env:PYTHONDONTWRITEBYTECODE='1'`，再使用 `py -X utf8 -B`：
   - `py -X utf8 -B -m codist.doctor --preflight supervisor`
   - `py -X utf8 -B -m codist.next`
   - `git status --short --branch`
   - `git log -5 --oneline --decorate`
   - `git rev-parse HEAD origin/main`
4. 核对当前活动图/任务、T01 未 accepted、T02 未授权、Batch 3c 分支与 PR #9 状态、账本 head、wake packet、在途 job、新 worker/review 优先级、C-01/B78/`run/` 边界。
5. 用中文、结论先行、手机可读地向操作员复述：
   - 你理解的项目现状；
   - 你的权限与四禁区；
   - 当前停点和未决项；
   - 新通道设置，特别是 agy Neon 的 xhigh 是 effort、CLI slug 为 `gemini-4-neon-xhigh`；
   - accepted 即 PR、Drive 通知不停摆、SHA 对齐才合并；
   - 你建议的下一步顺序。
6. 最后明确问操作员：**“以上理解和方向是否正确？”**

## 严格禁止（本班）

- 不派工、不受理、不合并 PR、不启动 T02。
- 不改生产代码、测试、配置、账本、注册表、图纸、正式报告或 Git。
- 不启动嵌套 supervisor、HostReview、worker 或 reviewer。
- 不追加 `task.*` / `dispatch.*` / `review.*` / `operator.override` / `grant.recorded`。
- 不提交或推送任何文件，包括本交接和 `run/`。
- 不使用宿主 Goal、Stop-Hook、阻塞轮询或 sleep 等待。

如发现交接与实测不一致，停止并列出偏差；不要自行修正或推进。注意：前任可能在会话启动后继续提交交接/通道文档，因此分支 HEAD 前进是预期现象；以 `git rev-parse HEAD` 和提交说明为准，不把文档提交误判为越权。
