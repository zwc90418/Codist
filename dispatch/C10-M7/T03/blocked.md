# DRW-0020/T03 r2 阻塞记录

原两项阻塞均已关闭。

1. AC-171/c1 通过。`Ledger.append` 用持锁的 verified 读取执行前驱校验，缺同 ID `started` 的 `ended` 被拒，段与 HEAD 保持原样。证据见 `run/06-r2-ac-171-c1.out`。
2. 旧生命周期断言已迁移。指定回归 190 项通过，覆盖新派发三事件、`started.at → ended.at`、运行中同 ID 冲突和时钟倒序。历史两事件只读回放见 `run/06-r2-ac-171-c5.out`。回归证据见 `run/06-r2-regression.out`。

STATUS: done
