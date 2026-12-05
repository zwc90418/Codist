DRW-0021/T05 r2 已修复。教学债缺有效操作员豁免、豁免过期或缺 `owner`、`due`、`status` 时，均报 `E_REVIEW_DEBT_SHAPE`。后续里程碑用同一运行 ID 作对比时，报 `E_FIELD_OUT_OF_RANGE`。

为让 `check` 和 `confirm` 使用完整收口时点，我额外修改了 [closure.py](F:/codist/src/codist/closure.py:804)，仅透传 `now`。

Teaching 7 项、c1–c4 独立验收、M6 夹具和 r1 指定回归 323 项均通过。[RUN10 基线](F:/codist/dispatch/C10-M7/RUN10.json:1)引用 `f64c9d1` 的历史记录（3220 项，跳过 2 项）。[r2 收据](F:/codist/dispatch/DRW-0021/T05/receipt.md:51)列出验证日志并保留 r1 阻塞历史。

STATUS: done