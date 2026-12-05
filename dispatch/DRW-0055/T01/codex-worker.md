T01 已实现：没有 `reviewers.json` 时，非 `code` 评审按各自的 `review.<type>` 选组；缺组明确拒绝，不回退到 `code`。平铺数组仍等价于 `review.code`，复用声明仍只对 `code` 生效。

C-01～C-05、54 项相关测试及 `drawing check` 均通过；9 项反证均如期变红。`review_channel.py` 保持 1402 行，`agents_config.py` 为 383 行。架构检查仍只有原有三条棘轮红。

额外的 worker 共享探针测试因旧夹具缺 `name` 和 `timeout_s` 失败；仅在内存补齐后通过。已在 `dispatch/DRW-0055/T01/report.md:1` 提出 `propose(fix-only)`，未改越界文件。独立评审留给督导。