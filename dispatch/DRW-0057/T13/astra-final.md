verdict: pass

- **P1 #2 已闭环**：`src/codist/closure.py:987-998` 在 staged 副本上统一调用 `Path.resolve()`；已有普通文件不进入可写集，而进入 `extra_locked`；目录/不存在路径保留尾斜杠语义后进入规范化可写集。
- **执行与收口使用同一身份**：`run_waiver_rerun` 在 `src/codist/closure.py:1020-1027`，`_collect` 在 `src/codist/closure.py:1069-1071` 均消费 `_resolve_workspace` 的结果。
- **执行侧无绕过**：`src/codist/closure.py:613-627` 对 workspace、locked 和实际写路径再次 `resolve()`；普通文件、父目录内身份文件、大小写变体、`.` 段、尾斜杠文件及 8.3 别名均会命中锁拒绝。
- **反例覆盖符合合同**：`tests/test_m10_waiver.py:1444-1447` 静态锁定 `CFG~1.JSO/ → order/cfg.json` 映射；`tests/test_m10_waiver.py:1448-1455` 将 `workspace: ["order"]` 与 `workspace: ["order/cfg.json/"]` 分为两个独立端到端用例，均要求隔离违规、绿门失败、`E_FIELD_OUT_OF_RANGE` 且零写。
- 未发现本 P1 范围内的 P0/P1/P2 静态新反例或回归。T12 #7 `mint_host_run()` 同进程可伪造按操作员裁定排除。
- 本次未运行测试或门禁；C-47～C-49 未作为本独立复审的已通过证据。