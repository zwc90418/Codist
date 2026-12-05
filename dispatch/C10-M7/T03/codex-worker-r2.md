DRW-0020/T03 r2 两项阻塞已关闭。

- `Ledger.append` 在写锁内读取已验证前驱，拒绝缺同 ID `started` 的 `ended` 和重复的 `started`。拒绝时账本段与 HEAD 均保持原样，`dispatch.end` 保留同一前置判定。
- 新派发按 `requested → started → ended` 验证，从 `started.at` 计时。运行中同 ID 重入返回冲突，`D-legacy-pair` 只读回放并保留原耗时。
- 四类 worker 的单轮上限均为 2 分钟，超时耗尽当轮，三轮独立。命令 runner 取规格超时与单轮上限的较小值，无类型的旧规格沿用 `timeout_s`。

`Events` + `Budget` 17 项、AC-171/c1–c5 逐条、指定回归 190 项全部退出 `0`。日志索引已写入 [收据](F:/codist/dispatch/C10-M7/T03/receipt.md:7)，[阻塞记录](F:/codist/dispatch/C10-M7/T03/blocked.md:1) 已更新。

STATUS: done