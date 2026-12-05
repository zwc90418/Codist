C8-C 的 8 处判定已改为显式传入时间。CLI 每次判定只取一次默认时钟，`arch/clock-allowlist.json` 已清空为 `[]`。所有修改的生产文件行数均未增长。

- `& $py -m codist.arch check arch/ARCH-0001.md` 的 `E_ARCH_CLOCK_READ` 为 **0**。命令仍退出 `2`，其中 4 条新增归层报错来自 CLI 对 `clock` 的直接依赖。报告已记录 `propose(repair)`。
- 定向测试共 328 条，326 通过、2 跳过。扩大回归共 1,051 条，仅有 2 条已在 `HEAD` 复现的仓库状态失败。

8 处签名与调用方、架构检查完整输出、测试命令及 `git diff --stat` 均见 [C8-C 报告](F:/codist/dispatch/C8-C/report.md:1)。