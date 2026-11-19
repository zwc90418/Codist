# C8-C r3：关掉 r2 的 P1-1、P2-1

先读 `dispatch/C8-C/codex-r2.md`。

## P1-1（真问题）：`prd register` 的豁免到期被两个时刻判

- 现象：注册入口用 `--now`（或默认时钟）一次取得时刻、派生本地日期交给契约债检查；但评审门另取 PRD 的 `confirmation.at` 判豁免是否过期。同一份豁免可能「按评审门的时刻有效、按注册时刻已过期」。
- 改法：注册入口把**同一个时刻**（`datetime`，带时区）传到评审门，评审门不再自己从 `confirmation.at` 推「现在」；契约债的 `today` 也从这同一个时刻派生。
- 测试：签署 `15:59Z`、豁免 `16:00Z` 到期、注册 `16:30Z` → 必须拒绝（即使同一天）；再来一例注册 `15:30Z` → 放行。

## P2-1（真问题）：绕过 `check_file` 的公共边界

- 现象：`drawing.check_file` 已保证「`now` 与 `today` 冲突即抛」；但直接调 `drawing.validate_machine` 或 `drawing_checks.run_checks` 可以传冲突的两个值。
- 改法：把「从 `now` 派生本地日期 / 两者冲突则拒绝」收敛成**一处**（例如 `drawing._verdict_time(now, today)`），凡是对外暴露、且同时接受 `now` 与 `today` 的函数（`check_file`、`validate_machine`、`drawing_checks.run_checks` 及其它同类）都必须经过它；不允许任何一个公共边界只收下两个值就直接下传。
- 测试：直接对 `validate_machine` 与 `run_checks` 传冲突值 → 必须拒绝；传一致值 → 正常。

## 硬规矩

只改 `src/codist/` 相关文件与测试；不碰 ARCH/ratchet/ledger/reviews/milestones/drawings/PROGRESS；不写 Git；不跑全量 discover；不 nest codex；行数只减不增；`arch check` 仍应是同样 9 条 error（8 条 clock 临时红 + 1 条 PRD pin）。

报告 `dispatch/C8-C/report-r3.md`，首行 `STATUS: done|blocked`；逐条给改法、测试、`arch check` 差异。
