C7-r2 的 P1/P2 已修复。ARCH 的注册与占位检查只有在上一已注册快照通过复核、PRD pin 确实变化、其余机器块内容完全一致时，才允许用逐条核验通过的 pins 覆盖空 scope。共享门 `review_record_gate.py` 增加了第二步要求的显式参数。

五组真实注册入口回归均通过。纯重钉追加一条 `arch.registered`。删除组件或修改设计均退出 `2`，临时账本和快照无新增。五种坏 pin 分别断言各自的直接诊断。

指定组合测试 `Ran 66 tests`，65 项通过，退出 `1`。唯一失败在基线代码上也能复现：`DRW-0008` 实际为 `@7`，断言仍预期 `@5`。`arch check` 退出 `2`，ARCH rev21 与评审仍钉 PRD rev33，当前已注册版本为 rev34。

退出码、诊断和 `git diff --stat` 已写入 [report-r2.md](F:/codist/dispatch/C7/report-r2.md:3)。