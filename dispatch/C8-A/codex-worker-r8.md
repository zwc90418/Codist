C8-A r8 已修复 P1-1、P2-1 和 P3-1。验收收据标记为 `STATUS: done`。 [report-r8.md](F:/codist/dispatch/C8-A/report-r8.md:1)

- `arch check` 在导入注册模块前验封。冷启动遇到缺失或语法损坏的 `clock.py` 时，JSON 和文本均报 `E_ARCH_CLOCK_STRUCTURE`，退出 `2`。实测 `codist.clock in sys.modules: False`。
- 码表和文档已同步核准字节、精确文件名、清理遮蔽项及更新封印的评审要求。普通裸名文件 `clock` 可共存，同名目录和链接仍会被拒绝。
- 定向测试 293 项，291 通过、2 跳过。主 ARCH 的完整 JSON 与 r7 基线逐字一致，仍为 6 条阻断、5 条告警。`arch.py` 增长 5 行，`arch_clock.py` 为 121 行。