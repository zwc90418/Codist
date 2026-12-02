T02 r6 已修复，待独立复评。`src/codist/channel_adapter.py:267` 只改一行：先确认 `kind` 和 `prefix` 都是内置 `str`，再比较快照。适配器仍为 **475/475 行**。

- 三个新用例均返回 `E_FIELD_OUT_OF_RANGE`，`mkdtemp` 和 runner 均为零调用；仅移除类型检查后三例全部变红，均实际成功并各调用一次。
- C-01～C-08、三个完整回归套件及 `drawing check` 均退出 0。
- 回执已写入 `dispatch/DRW-0054/T02/report-r6.md:1`。未改禁写项，未暂存或提交。