P0=0 / P1=2 / P2=0

- [P1] [report.md](<仓库根>/dispatch/M3/A6b/report.md:184)–[report.md](<仓库根>/dispatch/M3/A6b/report.md:190)：仍称 M1/M2 收口待完成，但当前账本已有 `milestone.closed` seq159/160，且 [M1 closure](<仓库根>/docs/closure/M1.json:2489) / [M2 closure](<仓库根>/docs/closure/M2.json:1220) 已记录对应序号。→ 刷新 §6 及最终状态说明，记录 seq159/160。

- [P1] [report.md](<仓库根>/dispatch/M3/A6b/report.md:166)：报告称 `tests/fixtures/close-cycle/ledger/*` 待恢复，但该副本的时间戳、事件哈希和 HEAD 已随 A6b 提交保留。→ 恢复基线，或明确证明这是有意更新并同步报告；不得作为候选证据。

已核对：三份候选与注册机器块去掉 `confirmation` 后逐字段一致；三份 `drawing_hash`、JSON 产物、registry、账本 seq154/157/158 一致；`@6` pin、ARCH 模块/层子集、引用入口及无循环、T03 14 条 `expected` 的真实 `run`、D-05 rev24/26/27/28 收据均无问题。未运行会写账本的检查命令。

存在上述 2 条未处置 P1；未发现 P0。