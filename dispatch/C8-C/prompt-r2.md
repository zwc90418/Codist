# C8-C r2：修 r1 的 P1-2、P2-1；P1-1 用 rev21 的层图证明

先读 `dispatch/C8-C/codex-r1.md`。

## P1-1（不修代码，只补证据）

`closure`(service) → `clock`(io)：现在报错是因为 **ARCH rev20 的 `service.depends_on` 只有 `["domain"]`**，而 rev21 会把 `io` 补进去（同一版还补 `clock` 归层）。也就是说 rev21 一注册这条边就合法，不需要改代码。
请在报告里写清：① `closure` 是 service、`clock` 归 io 之后 §3 允许 `service → domain / io`；② 你的复现用的是 rev20 的层图。
**顺带**：如果 `closure` 里 `from . import clock` 在模块顶层，确认它不在 import 期取钟（只在 `main` 里调）。

## P1-2（真问题，要修）

同一瞬间换一种 `--now` 写法，到期结论会翻转：`2026-11-20T00:30:00+08:00` 得 11-20，等价的 `2026-11-19T16:30:00Z` 得 11-19。

改法：**统一成本地日历日**。
- 默认路径与显式 `--now` 都先 `astimezone()`（本地时区）再 `.date()`；
- 受影响入口：`drawing`（RUN-DEBT/任务判定）、`closure`（manual AC）、`prd`（契约债到期）、`portability`（豁免到期）、`impact`（影响面日期）；
- 入口只取一次、整轮共用这个日期（跨午夜不变）；
- 测试：同一瞬时三种写法（`Z`、`+08:00`、默认）在**同一台机器**上必须得到同一个到期结论；不要断言具体是 19 还是 20（测试机时区不同）。另加一条：显式 `--now` 与默认路径的日期口径一致（同一时刻）。
- CLI 帮助里写清「日期口径 = 本地日历日」。

## P2-1（真问题，要修）

`drawing.check_file` 同时接受 `now` 与独立必填 `today`，Python 调用方可以令影响面按 20 日、RUN-DEBT 按 19 日判定。

改法（最小）：公共边界只认一个时间来源——给了 `now` 就由它派生唯一 `today`；需要只传 `today` 的调用方式就保留，但两者同时给且不一致时**拒绝**（明确错误码/文案），并补冲突用例。

## 硬规矩

只改 `src/codist/` 里本轮涉及的文件与相关测试、`docs/`（若帮助文本在文档里重复）；不碰 ARCH/ratchet/ledger/reviews/milestones/drawings/PROGRESS；不写 Git；不跑全量 discover；不 nest codex。行数只减不增。

报告 `dispatch/C8-C/report-r2.md`，首行 `STATUS: done|blocked`，逐条对应，含测试命令与结果、`arch check` finding 差异。
