# DRW-0064/T01 rev3 r9 修补记录

派工 `D-849de44623654df896dcbf4eeb9c9156` · 运行 `b5b3eaf0f8fa41f29ce7899c9299ef6c`

F-12 在账本锁内用恢复有效时刻复核原 journal 计划中每个缺失事件的时间。有效时刻较早，裁决返回 `E_FIELD_OUT_OF_RANGE`、路径 `/journal`、类型 `conflict`，原 pending 字节、账本和 ops 日志保持原样。到达计划后，补写使用同一锁内有效时刻，已有事件沿用已落账时刻。[裁决入口](../../../src/codist/supervisor.py#L248) · [supervisor_resume.py:110](../../../src/codist/supervisor_resume.py#L110)

| Finding | 回归与证据 |
|---|---|
| F-12 | 链尾 10:02、原计划 10:04，10:03 恢复失败但保留原字节，10:04 补写两条并同键幂等重放。修补前退出 1，修补后定向组退出 0。[F-12 回归](../../../tests/test_ledger_time_view.py#L507) · [F-12-red-unittest.out](run/r9-F-12-red-unittest.out) · [F04-F05-F12-unittest.out](run/r9-F04-F05-F12-unittest.out) |
| F-04 | 首条拒绝事件前中断，按原裁决恢复。定向组退出 0。[回归](../../../tests/test_ledger_time_view.py#L501) · [F04-F05-F12-unittest.out](run/r9-F04-F05-F12-unittest.out) |
| F-05 | 部分落账恢复保留已有事件时刻，补写前持久化缺失事件时刻，重放只使用已落账事件。定向组退出 0。[回归](../../../tests/test_ledger_time_view.py#L504) · [F04-F05-F12-unittest.out](run/r9-F04-F05-F12-unittest.out) |
| F-11 | 督导重建正式 bundle 时纳入 `supervisor_resume.py`，由 astra @3 核验覆盖。 |

journal 兼容组 6 项通过，覆盖旧 journal、已落账 pending 重放、拒绝载荷绑定及重新规划拒绝后的 pending 保留。注册门禁、退出码与摘要见 [receipt.md](receipt.md)。
