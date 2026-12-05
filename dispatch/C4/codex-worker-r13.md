C4-r13 已完成，收据为 `STATUS: done`。已移除测试夹具和证据脚本对旧闭包 API 的引用。`src/`、架构候选和 12 条允许清单均未改动，扫描判据保持 r12 原样。

- 工作树内：指定三模块 32 项通过；原 32 模块套件 320 项通过，均退出 `0`。见 `dispatch/C4/run/04-target-tests.out:1`。
- 全包扫描 100 个 Python 文件，12 次命中与 12 条登记逐 `(path, line)` 一致；五类负例均按预期退出 `2`。见 `dispatch/C4/run/05-clock-scan.out:1`。
- 真仓 `arch check` 退出 `0`，0 阻塞、20 告警；加 `--placeholder` 退出 `2`，唯一阻塞是 `E_PLACEHOLDER_MISSING`。见 `dispatch/C4/run/03-arch-check-after.out:36`。

文件哈希、各命令退出码和旧用例迁移原因见 `dispatch/C4/report-r13.md:1`。