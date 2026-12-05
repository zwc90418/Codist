P1-1 和 P2-1 已修复。报告首行为 `STATUS: done`。[report-r3.md](F:/codist/dispatch/C8-C/report-r3.md:1)

- `prd register` 用同一个带时区的时刻判定契约债和评审豁免。回归验证 `16:30Z` 拒绝、`15:30Z` 放行，本地同日到期也会拒绝。直接调用 `register_file` 时，限时评审豁免需要传入 `now`。
- 三个图纸公共入口统一校验 `now` 与 `today`。冲突即抛 `ValueError`，一致则继续正常校验。
- 定向测试 291 项通过、2 项跳过。`arch check` 改前改后输出逐字节一致，仍为 8 条 clock 错误、1 条 PRD pin 错误和 6 条警告。源码与测试合计减少 17 行。