r7 时钟修复已落地。授权判定缺少时钟或收到无效时钟时，`milestones confirm` 返回 `E_MS_ARCH_HOLD`。合法时钟用于判门和入账，新增测试逐字验证了 `milestones.confirmed.at`。

主判据 62 例全过，两组变异均按预期失败。ARCH 检查和 `git diff --check` 通过。

补跑的 `tests.test_registration_r4` 有 4 例仍要求忽略显式 `--now` 并使用墙钟。这些断言保留，冲突与验证证据已写入 [report-r7.md](/F:/codist/dispatch/M10/toolfix-b9/report-r7.md)。

STATUS: blocked