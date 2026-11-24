# DRW-0025 时间戳交代（据实）

## 真实时间序（本机文件 mtime + 账本事件）

| 时刻（+08:00） | 事实 | 证据 |
|---|---|---|
| 06:45:52 | 第一次干跑把 `--stage list` 的 30 条 block 落盘 | `dispatch/DRW-0025/dry-run-before.txt` mtime |
| 06:51:41 | 写干跑记录 `dry-run.md` | 文件 mtime |
| 06:51:44 | 干跑处置后重跑 `--stage list`，只剩 `E_PLACEHOLDER_MISSING` | `dispatch/DRW-0025/list-after.txt` mtime |
| 06:51:55 | 图纸机器块写入 `confirmation`（含 `drawing_hash`） | `drawings/DRW-0025.md` mtime |
| 06:51:56 | 写占位 `reviews/DRW-0025.rev1.placeholder.json` | 文件 mtime |
| **06:52:02** | `drawing.validated` **seq 425** 落账 | `ledger/current.jsonl`，`at=2026-11-24T22:52:02.173Z` |

## 一处我写错的时间戳（已记下，不在正文里改）

图纸机器块里的 `confirmation.at` 写的是 **`2026-11-25T07:10:00+08:00`**，比注册事件（06:52:02）**晚 18 分钟**。
这是我在写 confirmation 时**手填了一个凑整的未来时刻**，不是事实：真实的签署动作发生在 06:51:55。

- 机器块是**已注册字节**，改它 = 换 `drawing_hash`，必须走新 revision；而 `codist.drawing amend --reason repair`
  的 `repair` 语义是"只加 repair/fix-only"修订，改一个时间戳不在其列。
- 因此本轮**不改**已注册块，把事实留在本文件；`dry-run.md` 的 `at:` 已按真实 mtime 改为 `06:51:41`（那是我自己的过程记录，不受字节绑定）。
- **处置承诺**：DRW-0025 下一次自然修订（施工中一旦出现 `repair` 就是自然修订）必须把 `confirmation.at` 改成真实签署时刻；
  若到 M9 收口前都没有自然修订，收口批的图纸评审必须把这一条列为已知缺陷并在收口记录里写明"已接受/已修"。
- 同类既有先例：`DRW-0024` rev2 的 `confirmation.at=2026-11-24T10:40:00+08:00`，而它的 `drawing.validated`
  落账于 `2026-11-24T02:07:47Z`（=10:07:47+08:00），也是"签署时间晚于注册"。这是存量口径问题，不是本轮新引入的类别；
  本轮记在这里，避免它再被当成"没发生过"。
