`propose(repair)`：T04 在派工前置自查停手。`next --json` 确认当前派工为 `DRW-0024/T04`，但 AC-23 正例夹具不满足 rev1 的验收条件。

- **阻塞规则**：`drawings/DRW-0024.md:1214` 和 `drawings/DRW-0024.md:1234` 要求 C-04 正例的 `undeclared` 非空，且由 break 栏 finding 覆盖。
- **复核证据**：`verify_bundle` 退出 `0`，报告与束的字节绑定有效；独立读取束复算 `changed − declared` 仍为 `[]`，且 `reviews/RV-0007.json:31` 的 `findings` 也是空数组。绑定有效不等于正例达标。
- **请督导修复**：重建并重绑正例，让束至少包含一条未声明改动，由报告的 break 栏 finding 明确覆盖；保留 `check reviews/RV-0007 --blast` 命令不变，然后重新派工。

未启动 C-01 至 C-07 或自评审，未改代码、夹具、Git、账本，也未写入 `report.md`。

STATUS: propose