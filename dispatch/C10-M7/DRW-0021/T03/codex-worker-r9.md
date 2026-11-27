r9 已完成。统一入口在 `DRW-` 与 legacy 分流前拒绝含冒号、反斜杠、以 `.` 或 `/` 开头，或含空段、`.`、`..` 段的目标，返回 `E_FIELD_OUT_OF_RANGE`。回归确认非法目标调用 runner 0 次，账本无新增事件，`DRW-0021/T03`、`T01`、`offline` 仍兼容。[dispatch.py](F:/codist/src/codist/dispatch.py:404)

三组指定验证全部通过：派工事件 39 项，`Stage` 与 `Activation` 24 项，r1 回归 302 项。`py` 未找到解释器，改用本机 Python 3.12.9。

r9 已追加到收据，保留 r1–r8，日志已写入任务的 `run/` 目录。[receipt.md](F:/codist/dispatch/DRW-0021/T03/receipt.md:151)

STATUS: done