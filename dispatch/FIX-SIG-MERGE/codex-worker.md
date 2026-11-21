已修复 `E_STEP_USES_LATER_ENTRYPOINT` 的误判：签名剥掉 `{python}`、`-m` 和可选段 `[...]` 后，按顺序逐字比较所有剩余 token。不同旗标不再匹配，相同旗标仍会命中；不回溯已注册图。

两条新增回归均通过。四组测试退出码依次为 `0 / 0 / 1 / 0`；契约 E2E 的入口判定用例通过，唯一失败是 EP-04 在 `docs/TODO.md:1070` 报 `E_PORT_PATH`，已独立复现，未越界修改。

已写入 `dispatch/FIX-SIG-MERGE/report.md:1` 和 `dispatch/FIX-SIG-MERGE/receipt.md:1`。未改图纸、未写 Git、未发起评审，等待 astra 复审。