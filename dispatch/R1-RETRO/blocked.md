STATUS: resolved

# R1 过程中的数据阻塞（已由督导侧修正，保留为现场记录）

## 一句话

代码按题面判据实现后，DRW-0018 rev3 正常转 `superseded`；但
`reviews/REVIEW-DEBT.json` 的 items[23]（DRW-0020 rev1）与 items[24]
（DRW-0021 rev1）记录的 `artifact.hash` 与账本/注册快照的 `drawing_hash` 不符，
按判据 ① 只能继续 `unconsumed`（fail-closed）。worker 无权改 `reviews/`，
把两行修正留给督导；02:31 督导侧已修正，R1 随后转绿。

## 现场（02:28，督导修正前）

| item | 图纸 | item.artifact.hash | 账本 drawing.validated / 快照 drawing_hash | 一致 |
|---|---|---|---|---|
| 20 | DRW-0018 rev3 | `48d897b7…` | `48d897b7…` | 是 |
| 23 | DRW-0020 rev1 | `0d308b29…` | `89312655…` | 否 |
| 24 | DRW-0021 rev1 | `a3a90d58…` | `b8846454…` | 否 |

复核命令与完整输出：`dispatch/R1-RETRO/run/05-hash-proof.txt`。

## 当时的可执行下一步（已执行）

只改 `reviews/REVIEW-DEBT.json` 两行，不改判据：

```text
items[23].artifact.hash = 89312655a8ec83e87ac7ca6f78237b317adc780155d8a91daafcf444c7d0c5dc
items[24].artifact.hash = b8846454efb00449e4726335b3f610fa7526ece952866c6e0ce6965b84cc10a2
```

在 `%TEMP%` 副本里只改这两行后，`check` 已实测 exit 0、3 条 superseded：
`dispatch/R1-RETRO/run/07-fixed-hashes-check.txt`、`08-fixed-list-binding.json`。

## 当前状态

02:31 `reviews/REVIEW-DEBT.json` 被督导侧更新（mtime 02:31:01，worker 未写该文件）。
之后 `check --root .` exit 0；`list` 为 `verified 10 / superseded 3 / unconsumed 0`。
本文件不再代表阻塞；R1 的完成情况见 `report.md`。
