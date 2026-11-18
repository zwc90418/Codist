# C4 后续前置与范围

- 场景：真实 `ARCH-0001 rev20`。`arch check --placeholder` 退出 2，阻塞 `E_PLACEHOLDER_MISSING`（`src/codist/arch_register.py:263`，复跑见 `run/03-arch-check-after.out`）。本轮无权写 reviews 或 confirmation；下一步由督导独立复核，再办理应有评审记录及签字。
- C4-r5 六项修复均已通过定向验证；注册文本成功和失败都在 `src/codist/arch.py:100` 打印 `warnings`。剩余注册前置不是本轮实现阻塞，见 `dispatch/C4/report-r5.md`。
- `src/codist/arch_register.py:458` 继续使用事件封套 `@3` 承载内容 `@4`，离线测试已验证；若以后批准事件封套升版，须同步改账本校验和投影消费者。本轮不登记该迁移为完成。
