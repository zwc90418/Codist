DRW-0008 rev5 的 P1、P2 修订已完成。`--stage list` 实测退出 `2`，唯一 finding 是 `E_PLACEHOLDER_MISSING`，待督导为 rev5 补评审占位。[完整门禁收据](F:/codist/dispatch/A2-DRW-0008/run/12-r3-check-list.out:1)

- `T01/C-02` 与 `T03/C-01` 已引用同一份整模块回归收据，并移除两条过时的缺收据判据。两处引用均逐字匹配原命令，收据记录 11 项通过、退出 `0`。[回归收据](F:/codist/dispatch/A2-DRW-0008/run/11-r3-register.out:1)
- `T05/D-01` 已明确上下文注入是尚未实现的 `G-3 / M3` 目标，验收仍为 9 closed / 1 open。[交付物定义](F:/codist/drawings/DRW-0008.md:1070)
- 干跑哈希前缀已更新为 `8351a14b`，缺口 9–11 的处置表保留。[干跑记录](F:/codist/dispatch/DRW-0008/dry-run.md:63)

`report-r4.md` 已记录注册阻塞状态、三处改动及完整 `drawing_hash`。[收尾报告](F:/codist/dispatch/A2-DRW-0008/report-r4.md:1)