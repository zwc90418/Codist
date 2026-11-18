F01–F05 已返工并复跑，`report.md` 已标记 `STATUS: done`。旧签字与绑定证据已归档；rev3 **未签、未注册**，账本仍是 rev2（seq274）。

- 35 条 wiring 负例全部匹配；51 步中 50 步通过，`T08-C-11` 因缺同版评审保留 pending。14 项探针和 79 项目标测试全部通过。
- W-15、W-18 均以 `--dry-run` 退出 0；真实 ARCH 索引和其余受保护文件字节不变。
- 未签稿 130310 字节；完整 `drawing_hash`、Markdown SHA-256 和各命令退出码见 [报告](F:/codist/dispatch/A1-DRW-0014-rev3/report.md:1)，逐项证据见 [收据](F:/codist/dispatch/A1-DRW-0014-rev3/receipt.md:28)。

待督导重签，评审落盘后复跑 `T08-C-11`，注册后复跑真实根 `plan --check`。未发起评审、未跑全量套件、未执行 Git 写操作。