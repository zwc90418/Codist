# FIX-REVIEW-ENTRY 证据脱敏说明

为遵守“仓库内不写机器路径”的规则，`run/03-dry-run.out`、`run/06-dry-run-r2.out`、
`run/07-bare-codex-r2.out` 中的本机绝对路径已替换为占位符，原始输出未入库。

| 文件 | 日志中出现的占位符 |
|---|---|
| `03-dry-run.out` | `<repo>` |
| `06-dry-run-r2.out` | `<codex.cmd>`、`<repo>` |
| `07-bare-codex-r2.out` | `<python312>` |

替换只影响路径文本，不改变 argv 顺序、退出码、`[WinError 2]` 事实或审查结论。
