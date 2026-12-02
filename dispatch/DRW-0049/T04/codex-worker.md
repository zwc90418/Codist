**T04 部分完成，申请 `repair`；C-01 未通过。** 回执见 `dispatch/DRW-0049/T04/report.md:1`。

- 已交付只读 `arch headroom`：生效行限 400，逐文件复核 158 个文件，50 个超限文件的剩余额度全部吻合。
- `headroom` 离线用例、91 个现有回归均通过；`arch check` 退出 0，无 `block`。
- 四个指定用例已落盘，三个事件用例仍报 `E_CAPABILITY`。临时账本实证：只注册事件表会让非法层写入并通过回读，因此没有开放该事件。

请扩写集至 `src/codist/ledger_store.py` 和 `tests/test_event_payload_shapes.py`，以接通写入与回读的快照校验，并补齐 `GOOD` 正例。未写实际账本、未运行评审、未执行 Git 写操作。