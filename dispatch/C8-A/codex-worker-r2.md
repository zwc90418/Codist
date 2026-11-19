C8-A r2 已完成，回归证据见 [report-r2.md](/F:/codist/dispatch/C8-A/report-r2.md:1)。

- 永久时钟例外仅限四个核准写入点。判定读钟省略 `due` 会报 `E_ARCH_CLOCK_READ`。
- 失去全部组件归属的 REQ 现在必须纳入评审。层或模块变更时，`REQ-94` 只有在钉住的 PRD 中存在才加入范围，缺失时发出告警。
- 旧规模基线兼容 `due`，超出基线仍会被拒。新图纸引用退役码 `E_ARCH_RATCHET_OVERDUE` 会被拒。

定向测试 142 项通过，1 项因 Windows 符号链接权限跳过。`arch check` 仍仅因既有 PRD 旧钉退出 2，ARCH 钉住 rev33，当前已注册到 rev34。