P0-1、P0-2、P1-3、P1-4 均已实现，逐项回执和命令输出见 `dispatch/DRW-0049/T01/report-r3.md:1`。

四组指定验证中三组通过：棘轮测试 17 项、账本契约测试 43 项；`arch check` 退出码为 0，无 `block`，仅保留两条允许的告警。六个文件均未超额度。

**验收仍阻塞**：第三组有 13 个断言失败。`tests/test_m10_grant.py:51`、`tests/test_m10_grant.py:191`、`tests/test_m10_grant.py:216` 的旧夹具省略了 `milestone`，却期望匹配 `M10A` 授权，与 P0-2 冲突。该文件不在 rev3 写集，未修改；仅在内存补齐这三处后，第三组 54 项全过。

请授权将 `tests/test_m10_grant.py:51` 纳入写集，补齐三处夹具后重跑四组。