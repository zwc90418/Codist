# RUN10B-REV2 收据

工作目录：`E:\codist_run10b`。全部 3 次 `codist` 调用均追加到 `E:\codist_run10b\run\gates.log`，前缀为 `RUN10B-REV2 |`。

| 次序 | 命令 | 退出码 | 摘要 |
|---|---|---:|---|
| 1 | `E:\codist_run10b\plugins\codist\bin\codist.cmd drawing check E:\codist_run10b\drawings\DRW-0001.md --stage list` | 2 | rev2 干跑/占位未绑定；入口属主、red 真调用、hash authority、SQL 入口步及产物使用检查拒绝。修正真实归属、点号目标和调用证据，未删步骤或交付物。 |
| 2 | `E:\codist_run10b\plugins\codist\bin\codist.cmd drawing check E:\codist_run10b\drawings\DRW-0001.md --stage list` | 0 | 绑定 rev2 dry-run/placeholder 后通过；4 条 `W_E2E_COVERS_DECLARED`、6 条 `W_ORDER_DECLARED_ONLY`，无错误。 |
| 3 | `E:\codist_run10b\plugins\codist\bin\codist.cmd drawing check E:\codist_run10b\drawings\DRW-0001.md --stage full` | 0 | 首次 full 注册 rev2；同上 10 条非阻断告警，无错误。 |

表中路径为绝对路径；实际从上述工作目录使用等价相对路径，原始命令见 `gates.log`。没有重跑 full。

## 只读核对

- `python.exe -X utf8 -`（内联读取脚本，退出 0）：对比 `E:\codist_run10b\drawings\DRW-0001.rev1.json`、`E:\codist_run10b\drawings\DRW-0001.md` 与 `E:\codist_run10b\prd\PRD-0001.md`。13 个 AC 的 26 个 case 均在原认领任务找到唯一 green 步骤，`AC/case`、命令、`expect_exit` 不变；8 个任务和 36 个交付物保留，唯一新增步骤 `C-08-20`。PowerShell `ConvertFrom-Json` 独立复数为 `8/57/36/13/26 → 8/58/36/13/26`（退出 0）。
- `Get-Content` / `ConvertFrom-Json` / `Get-FileHash -Algorithm SHA256`（退出 0）：`E:\codist_run10b\drawings\REGISTRY.json` 保留 rev1，最高版本为 rev2；`E:\codist_run10b\ledger\current.jsonl` 保留 rev1 的 seq 5，新增 rev2 的 `drawing.validated` seq 6。Python 只读 `Ledger.verify()` 独立复验 6 条事件，未写账本。
- 冻结工具 `drawing_hash` 重算等于签名、`E:\codist_run10b\reviews\DRW-0001.rev2.placeholder.json`、注册表、事件及工具快照：`c118e67759fe7f074c967d742e8ea7880cb2b3994c10fd613d8374ad0e552675`。
- `E:\codist_run10b\drawings\DRW-0001.rev2.json` 的文件 SHA-256 与 seq 6 的 `json_hash` 一致：`342eb986035c5512423dca107027b96ea98b976c22c42365d5b585e8aba6b2c6`。
- `Copy-Item` 后以 `Get-FileHash -Algorithm SHA256` 核对原件与副本：`E:\codist_run10b\run\gates.log` → `gates.log`；`E:\codist_run10b\drawings\DRW-0001.md` → `DRW-0001.rev2.candidate.md`（退出 0）。

这是注册收据，不是 26 个 case 的运行回执，不证明独立复审或开工条件。
